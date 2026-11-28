import { useEffect, useState } from "react";
import { useHistory } from "react-router-dom";
import useFormContext from "../hooks/useFormContext";
import { fetchRecommendationsByGenre, fetchRecommendationsByDescription } from "../api";  

const Recommendations = () => {
    //get context and history
    const {data, setData} = useFormContext();
    const history = useHistory();

    //get indices and initialise recommendedBooks
    const [recommendedBooks, setRecommendedBooks] = useState([]);
    const [error, setError] = useState(false);
    const [choices, setChoices] = useState(["", "", ""]);

    const handle = (event) => {
        const position = Number(event.target.name);
        const value = event.target.value;
        setChoices(previous => previous.map((choice, i) => i === position ? value : choice));
    };

    const handleNext = () => {
        setData(previous => ({ ...previous, chosenIndices: choices.map(Number) }));
        history.push("/final-recommendations");  
    };

    //get recommendations from api
    useEffect(() => {
        let active = true;
        const request = data.descInputData
            ? fetchRecommendationsByDescription(data.descInputData)
            : fetchRecommendationsByGenre(data.genreInputData);
        request.then(books => { if (active) setRecommendedBooks(books); })
               .catch(() => { if (active) setError(true); });
        return () => { active = false; };
    }, [data.descInputData, data.genreInputData]);

    if (error) return <p role="alert">Recommendations are unavailable. Please try again later.</p>;
    if (!recommendedBooks.length) return <p role="status">Loading recommendations…</p>;

    return (
        <div className="recommendations">
          <div className="page-layout">
            
            <div className="dropdown-section">
              <h1>{data.fname ? data.fname : 'Guest'}, here are your first set of recommendations</h1>
              <h3>Select which three of these you like best:</h3>
              <div className="form-container">
                <form>
                  {[...Array(3)].map((_, index) => (
                    <div key={`chosen${index}`}>
                      <select
                        aria-label={`Book choice ${index + 1}`}
                        name={`${index}`}
                        value={choices[index]}
                        onChange={handle}
                      >
                        <option value="">Choose a book</option>
                        {recommendedBooks.map((element, i) => (
                          <option key={i} value={element.index}>
                            {element.title}
                          </option>
                        ))}
                      </select>
                    </div>
                  ))}
                </form>
                <button id="genre-button" type="button" disabled={choices.includes("")} onClick={handleNext}>
                  GET RECS!
                </button>
              </div>
            </div>
      
            <div className="recommendations-list">
              {recommendedBooks.map((book) => (
                <div key={book.index} className="book-item">
                  <img src={book.image || "default-cover.jpg"} alt={book.title} />
                  <h3>{book.title}</h3>
                  <p>Rating: {book.rating}</p>
                  <p>ISBN13: {book.isbn13}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
    );
      
};

export default Recommendations;
