import { BrowserRouter as Router, Route, Routes } from "react-router-dom";

import "./App.css";

import MuiNavbar from "./navbar/MuiNavbar";
import Dashboard from "./screens/Dashboard";
import CandidateGraph from "./components/RechartsGraph/CandidateGraph";

function App() {
  return (
    <Router>
      <MuiNavbar />
      <Routes>
        <Route exact path="/" element={<Dashboard />} />
        <Route exact path="/login" element={<CandidateGraph/>} />
        <Route exact path="/recovery-password" />
        <Route path="*" />
      </Routes>
    </Router>
  );
}

export default App;
