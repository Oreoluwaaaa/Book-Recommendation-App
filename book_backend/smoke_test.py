"""Check serving artifacts, both recommendation flows, and browser access."""
import numpy as np

from app import app, load_model_once, load_resources_once


def main():
    books, embeddings, _, _ = load_resources_once()
    model = load_model_once()
    # Include rows on either side of the historical catalog omissions.
    positions = [0, 6969, 6970, 7835, 7866, 7954, len(books) - 1]
    expected = model.encode(books.iloc[positions].description.tolist())
    np.testing.assert_allclose(expected, embeddings[positions], atol=1e-4, rtol=1e-4)

    client = app.test_client()
    assert client.post("/recommendations/final-recs", json={"chosenIndices": [len(books)]}).status_code == 400
    for origin in ["http://localhost:3000", "https://bookrecsapp.netlify.app"]:
        headers = {"Origin": origin, "Access-Control-Request-Method": "POST",
                   "Access-Control-Request-Headers": "Content-Type"}
        preflight = client.options("/recommendations/description", headers=headers)
        assert preflight.status_code == 204
        assert preflight.headers["Access-Control-Allow-Origin"] == origin
        for route, payload in [
            ("genre", {"genres": ["mystery"]}),
            ("description", {"description": "A mystery set in a library"}),
        ]:
            response = client.post("/recommendations/" + route, json=payload, headers={"Origin": origin})
            assert response.status_code == 200 and len(response.json) == 10
            assert response.headers["Access-Control-Allow-Origin"] == origin
            for item in response.json:
                assert item["title"] == books.iloc[item["index"]].title
            choices = [book["index"] for book in response.json[:3]]
            final = client.post("/recommendations/final-recs", json={"chosenIndices": choices})
            assert final.status_code == 200 and final.json
            assert all({"title", "isbn13", "rating", "image"} <= book.keys() for book in final.json)
    print("PASS: artifacts, sampled book/vector alignment, genre, description, final choices and CORS")


if __name__ == "__main__":
    main()
