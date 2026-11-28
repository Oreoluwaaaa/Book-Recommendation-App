import os
from http import HTTPStatus

import numpy as np
from flask import Flask, jsonify, request
from flask_cors import CORS
from werkzeug.exceptions import HTTPException

from catalog import DATA, load_encoder, validate
from recSystem import (
    generate_clusters,
    generate_genre_embeddings,
    get_user_genre,
    getting_books_data,
    predict_book_with_description,
    predict_book_with_genre,
    predict_new_book,
)

ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "https://bookrecsapp.netlify.app",
]
if os.environ.get("BOOKREC_PREVIEW_ORIGIN"):
    ALLOWED_ORIGINS.append(os.environ["BOOKREC_PREVIEW_ORIGIN"])

ALLOWED_METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]
ALLOWED_HEADERS = ["Content-Type", "Authorization"]

app = Flask(__name__)

# Register CORS before routes so all responses can receive CORS headers.
CORS(
    app,
    resources={r"/*": {"origins": ALLOWED_ORIGINS}},
    methods=ALLOWED_METHODS,
    allow_headers=ALLOWED_HEADERS,
    max_age=3600,
)


@app.after_request
def ensure_cors_headers(response):
    origin = request.headers.get("Origin")
    if origin in ALLOWED_ORIGINS:
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Access-Control-Allow-Methods"] = ", ".join(ALLOWED_METHODS)
        response.headers["Access-Control-Allow-Headers"] = ", ".join(ALLOWED_HEADERS)
        response.headers["Vary"] = "Origin"
    return response


# Initialize lazily so startup stays healthy even if model/cache init fails.
booksdf = None
desc_embeddings = None
cluster_map = None
kmeans_genre = None
resources_error = None

sbert_model = None
model_error = None


genre_map = {
    "art": 0,
    "biography": 1,
    "books": 2,
    "business": 3,
    "chick-lit": 4,
    "christian": 5,
    "classics": 6,
    "comics": 7,
    "contemporary": 8,
    "cookbooks": 9,
    "crime": 10,
    "fantasy": 11,
    "fiction": 12,
    "gay-and-lesbian": 13,
    "graphic-novels": 14,
    "historical-fiction": 15,
    "history": 16,
    "horror": 17,
    "humor-and-comedy": 18,
    "manga": 19,
    "memoir": 20,
    "music": 21,
    "mystery": 22,
    "nonfiction": 23,
    "paranormal": 24,
    "philosophy": 25,
    "poetry": 26,
    "psychology": 27,
    "religion": 28,
    "romance": 29,
    "science": 30,
    "science-fiction": 31,
    "self-help": 32,
    "spirituality": 33,
    "sports": 34,
    "suspense": 35,
    "thriller": 36,
    "travel": 37,
    "young-adult": 38,
}


def load_resources_once():
    global booksdf, desc_embeddings, cluster_map, kmeans_genre, resources_error

    if booksdf is not None and desc_embeddings is not None and cluster_map is not None and kmeans_genre is not None:
        return booksdf, desc_embeddings, cluster_map, kmeans_genre

    if resources_error is not None:
        raise RuntimeError("Resource initialization failed") from resources_error

    try:
        booksdf = getting_books_data(DATA / "books.csv")
        desc_embeddings = np.load(DATA / "desc_embeddings.npy", allow_pickle=False)
        validate(booksdf, desc_embeddings)
        genre_list = generate_genre_embeddings(booksdf, genre_map)
        cluster_map, kmeans_genre = generate_clusters(genre_list)
    except Exception as exc:
        resources_error = exc
        app.logger.exception("Failed to initialize recommendation resources")
        raise

    return booksdf, desc_embeddings, cluster_map, kmeans_genre


def load_model_once():
    global sbert_model, model_error

    if sbert_model is not None:
        return sbert_model

    if model_error is not None:
        raise RuntimeError("Model initialization failed") from model_error

    try:
        sbert_model = load_encoder()
    except Exception as exc:
        model_error = exc
        app.logger.exception("Failed to initialize sentence-transformer model")
        raise

    return sbert_model


def serialize_recommendations(recommendations):
    return [
        {
            "title": title,
            "isbn13": str(isbn13),
            "rating": float(rating),
            "image": str(image),
            "index": int(i),
        }
        for (title, isbn13, rating, image, i) in recommendations
    ]


@app.route("/", methods=["GET"])
def index():
    return jsonify({"status": "ok"}), HTTPStatus.OK


@app.route("/healthz", methods=["GET"])
def healthz():
    return jsonify({"status": "ok"}), HTTPStatus.OK


@app.route("/recommendations/description", methods=["POST", "OPTIONS"])
def desc_recommendation():
    if request.method == "OPTIONS":
        return "", HTTPStatus.NO_CONTENT

    data = request.get_json(silent=True) or {}
    user_desc = data.get("description") if isinstance(data, dict) else None
    if not isinstance(user_desc, str) or not user_desc.strip():
        return jsonify({"error": "'description' is required"}), HTTPStatus.BAD_REQUEST

    try:
        current_booksdf, current_desc_embeddings, _, _ = load_resources_once()
        current_model = load_model_once()
        recommendations = predict_book_with_description(
            user_desc,
            current_booksdf,
            current_model,
            current_desc_embeddings,
        )
        return jsonify(serialize_recommendations(recommendations)), HTTPStatus.OK
    except Exception:
        app.logger.exception("Description recommendation failed")
        return jsonify({"error": "Recommendation model unavailable"}), HTTPStatus.SERVICE_UNAVAILABLE


@app.route("/recommendations/genre", methods=["POST", "OPTIONS"])
def genre_recommendation():
    if request.method == "OPTIONS":
        return "", HTTPStatus.NO_CONTENT

    data = request.get_json(silent=True) or {}
    user_genre = data.get("genres") if isinstance(data, dict) else None

    if not isinstance(user_genre, list):
        return jsonify({"error": "'genres' must be a list"}), HTTPStatus.BAD_REQUEST

    if any(not isinstance(genre, str) or (genre and genre not in genre_map) for genre in user_genre):
        return jsonify({"error": "Unknown genre"}), HTTPStatus.BAD_REQUEST

    try:
        current_booksdf, _, current_cluster_map, current_kmeans = load_resources_once()
        user_genre_vector = get_user_genre(genre_map, user_genre)
        recommendations = predict_book_with_genre(
            user_genre_vector,
            current_kmeans,
            current_cluster_map,
            current_booksdf,
        )
        return jsonify(serialize_recommendations(recommendations)), HTTPStatus.OK
    except Exception:
        app.logger.exception("Genre recommendation failed")
        return jsonify({"error": "Recommendation resources unavailable"}), HTTPStatus.SERVICE_UNAVAILABLE


@app.route("/recommendations/final-recs", methods=["POST", "OPTIONS"])
def final_recommendation():
    if request.method == "OPTIONS":
        return "", HTTPStatus.NO_CONTENT

    data = request.get_json(silent=True) or {}
    chosen_indices = data.get("chosenIndices") if isinstance(data, dict) else None

    if not isinstance(chosen_indices, list):
        return jsonify({"error": "'chosenIndices' must be a list"}), HTTPStatus.BAD_REQUEST

    try:
        current_booksdf, current_desc_embeddings, current_cluster_map, current_kmeans = load_resources_once()
        indices = []
        for value in chosen_indices:
            if isinstance(value, str) and value.isascii() and value.isdecimal() and len(value) <= 10:
                value = int(value)
            if type(value) is not int or not 0 <= value < len(current_booksdf):
                return jsonify({"error": "Invalid book index"}), HTTPStatus.BAD_REQUEST
            indices.append(value)
        current_model = load_model_once()

        recommendations = []
        for index in indices:
            recommendations.extend(
                predict_new_book(
                    index,
                    current_booksdf,
                    genre_map,
                    current_kmeans,
                    current_cluster_map,
                    current_model,
                    current_desc_embeddings,
                )
            )

        response = [
            {
                "title": title,
                "isbn13": str(isbn13),
                "rating": float(rating),
                "image": str(image),
            }
            for (title, isbn13, rating, image) in recommendations
        ]
        return jsonify(response), HTTPStatus.OK
    except Exception:
        app.logger.exception("Final recommendation failed")
        return jsonify({"error": "Recommendation model unavailable"}), HTTPStatus.SERVICE_UNAVAILABLE


@app.errorhandler(HTTPException)
def handle_http_exception(error):
    return jsonify({"error": error.description}), error.code


@app.errorhandler(Exception)
def handle_unhandled_exception(error):
    app.logger.exception("Unhandled exception: %s", error)
    return jsonify({"error": "Internal server error"}), HTTPStatus.INTERNAL_SERVER_ERROR


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
