import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter, Route } from "react-router-dom";
import { useState } from "react";
import FormContext from "../context/FormContext";
import { fetchRecommendationsByDescription, fetchFinalRecommendations } from "../api";
import Recommendations from "./Recommendations";
import FinalRecommendations from "./FinalRecommendations";

jest.mock("../api", () => ({
  fetchRecommendationsByDescription: jest.fn(),
  fetchFinalRecommendations: jest.fn(),
}));

function TestFlow() {
  const [data, setData] = useState({ descInputData: "A mystery", chosenIndices: [] });
  return (
    <FormContext.Provider value={{ data, setData }}>
      <MemoryRouter initialEntries={["/recommendations"]}>
        <Route exact path="/recommendations" component={Recommendations} />
        <Route path="/final-recommendations" component={FinalRecommendations} />
      </MemoryRouter>
    </FormContext.Provider>
  );
}

test("submits book indices even when two titles match", async () => {
  fetchRecommendationsByDescription.mockResolvedValue(
    [0, 6970, 9995].map(index => ({ index, title: "Shared title", isbn13: String(index) }))
  );
  fetchFinalRecommendations.mockResolvedValue([{ title: "Final book", isbn13: "123" }]);
  render(<TestFlow />);
  const selectors = await screen.findAllByRole("combobox");
  const button = screen.getByRole("button", { name: "GET RECS!" });
  expect(button.disabled).toBe(true);
  [6970, 9995, 0].forEach((value, i) =>
    fireEvent.change(selectors[i], { target: { value: String(value) } })
  );
  fireEvent.click(button);
  await screen.findByText("Final book");
  expect(fetchFinalRecommendations).toHaveBeenCalledWith([6970, 9995, 0]);
});

test("shows a failed request instead of empty selectors", async () => {
  fetchRecommendationsByDescription.mockRejectedValue(new Error("unavailable"));
  render(<TestFlow />);
  expect((await screen.findByRole("alert")).textContent).toContain("unavailable");
  expect(screen.queryAllByRole("combobox")).toHaveLength(0);
});
