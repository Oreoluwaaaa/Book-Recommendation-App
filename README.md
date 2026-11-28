# Book Recommendation App

Netlify builds the frontend for `bookrecsapp`. Google Cloud project `carbide-primer-450918-b6` hosts the API in `us-central1`. The release image path is `us-central1-docker.pkg.dev/carbide-primer-450918-b6/bookrec/api`.

## Overview
The Book Recommendation App is a full-stack application that provides personalized book recommendations based on user preferences. Users can choose recommendations by selecting genres or describing the kind of books they are interested in, and the app will generate recommendations using machine learning and backend services. The app includes a carousel feature displaying various book covers and offers a final selection of books based on user choices.

## Table of Contents
1. [Features](#features)
2. [Tech Stack](#tech-stack)
3. [Folder Structure](#folder-structure)
4. [Installation](#installation)
5. [Usage](#usage)
6. [API Endpoints](#api-endpoints)
7. [Components](#components)
8. [Context Management](#context-management)
9. [Contributing](#contributing)
10. [License](#license)

## Features
- **User Registration**: Collects basic user information like name and email.
- **Recommendation Methods**: Users can get book recommendations by either:
  - Selecting favorite genres
  - Providing a description of preferred books
- **Carousel Display**: Displays a carousel of book covers on the main pages.
- **Final Recommendations**: Users select their favorite books from an initial list, which leads to a final, refined set of recommendations.
- **Responsive UI**: Adapted for both desktop and mobile devices.

## Tech Stack
- **Frontend**: React, React Router, Axios
- **Backend**: Flask, SBERT (Sentence-BERT) for natural language processing and generating recommendations
- **Database**: CSV file for book data, `.npy` file for embeddings
- **Styling**: CSS with responsive design

## Folder Structure

- `book_ux/` contains the React app and npm lockfile.
- `book_backend/` contains Flask, the Dockerfile and `data/` with the catalog, ordered book IDs, embeddings and checksums.
- `project_files/` and `rawdata/` contain the original research. Production uses the artifacts in `book_backend/data/`.

## Installation

From the repository root, build and run the API locally:

```sh
docker build --build-arg SOURCE_SHA="$(git rev-parse HEAD)" -t bookrec-api book_backend
docker run --rm -p 8080:8080 bookrec-api
```

For Python development, create a Python 3.12 virtual environment, install `book_backend/requirements.txt`, and run `python book_backend/app.py`. The first native run needs the pinned MiniLM model in the Hugging Face cache or network access. The container packages the model at build time.

Start the frontend in another terminal:

```sh
cd book_ux
npm ci
npm start
```

Open `http://localhost:3000`. Local requests default to `http://localhost:8080`. Netlify reads the production build command, output directory, SPA routing and API URL from `netlify.toml`. Set `REACT_APP_API_URL` for a preview build and `BOOKREC_PREVIEW_ORIGIN` on its candidate API to the exact preview origin.

Regenerate serving data after a catalog or encoder change with `python book_backend/catalog.py`. Commit the CSV, matrix, and manifest together. Run `python book_backend/smoke_test.py` to check the release offline after the model is available. The build and API both validate the artifact hashes and ordered IDs.

## Release and rollback

Build the frontend and backend from the same clean commit. For Cloud Build use `cloudbuild.yaml` with a writable Artifact Registry image path as `_IMAGE` and the full commit as `_SOURCE_SHA`. Deploy the resulting image by digest to a tagged, zero-traffic Cloud Run revision. Check the candidate with a Netlify preview before assigning traffic or publishing the production frontend. Confirm the actual service URL matches the production setting in `netlify.toml`.

Record the prior Netlify published deploy ID, Cloud Run traffic split and image digest before cutover. Restore the recorded traffic split and republish the prior Netlify deploy if verification fails. Keep the historical repositories until a working rollback has been exercised.

## Usage
1. **User Info Entry**: Enter your name and email to start.
2. **Choose Recommendation Method**: Select your preferred method for recommendations (by genre or by description).
3. **Get Initial Recommendations**:
   - **By Genre**: Select up to five genres in order of preference.
   - **By Description**: Enter a description of the kind of books you enjoy.
4. **Final Selection**: From the initial recommendations, choose your top three favorites to receive the final recommendations.

## API Endpoints
The backend Flask API provides the following endpoints:

1. `POST /recommendations/description`: Fetches recommendations based on a user-provided description.
2. `POST /recommendations/genre`: Fetches recommendations based on selected genres.
3. `POST /recommendations/final-recs`: Fetches the final recommendations based on the user’s choices.

## Components
### Main Components in `src/components`
- **Carousel.js**: Displays a scrolling carousel of book cover images.
- **UserInfo.js**: Form for collecting user’s name and email.
- **ChooseRecMethod.js**: Interface for selecting the recommendation method.
- **Genres.js**: Allows users to select genres for recommendations.
- **DescriptionInput.js**: Form for user to describe their book preferences.
- **Recommendations.js**: Displays initial recommendations and allows users to choose three favorites.
- **FinalRecommendations.js**: Shows the final set of book recommendations based on user selections.

## Context Management
`FormContext` and `useFormContext` provide context management for handling user input and choices throughout the app:
- **FormContext**: Stores user data, such as name, email, chosen genres, and indices of selected recommendations.
- **useFormContext**: Custom hook for accessing and updating context data in various components.




