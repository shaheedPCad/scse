import { BrowserRouter, Routes, Route } from "react-router-dom";
import { SearchPage } from "./pages/SearchPage";
import { TelemetryPage } from "./pages/TelemetryPage";
import { ErrorBoundary } from "./components/ErrorBoundary";

export default function App() {
  return (
    <BrowserRouter>
      <ErrorBoundary>
        <Routes>
          <Route path="/" element={<SearchPage />} />
          <Route path="/telemetry" element={<TelemetryPage />} />
        </Routes>
      </ErrorBoundary>
    </BrowserRouter>
  );
}
