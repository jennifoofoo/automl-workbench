// import React from "react";
// import axios from "axios";
// import { render, fireEvent, wait } from "@testing-library/react";
// import SendConfigurationButton from '../components/Configurator/Buttons/SendConfigurationButton.js'
//
// jest.mock("axios");
//
// describe("SendConfigurationButton", () => {
//   it("should call the post method from axios 3 times with correct data and call the onSetAllowLabel function", async () => {
//     const mockOnSetAllowLabel = jest.fn();
//     const { getByText } = render(
//       <SendConfigurationButton
//         controller={{ config: { controller: "data" } }}
//         optimizer={{ config: { optimizer: "data" } }}
//         evaluator={{ config: { evaluator: "data" } }}
//         onSetAllowLabel={mockOnSetAllowLabel}
//       />
//     );
//
//     fireEvent.click(getByText("Set Components"));
//
//     expect(axios.post).toHaveBeenCalledTimes(3);
//     expect(axios.post).toHaveBeenCalledWith(
//       "http://localhost:50000/set-controller-config",
//       { controller: "data" }
//     );
//     expect(axios.post).toHaveBeenCalledWith(
//       "http://localhost:50000/set-optimizer-config",
//       { optimizer: "data" }
//     );
//     expect(axios.post).toHaveBeenCalledWith(
//       "http://localhost:50000/set-evaluator-config",
//       { evaluator: "data" }
//     );
//
//     await wait(() => {
//       expect(mockOnSetAllowLabel).toHaveBeenCalledWith(true);
//     });
//   });
// });
