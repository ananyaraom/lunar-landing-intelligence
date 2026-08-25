import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
} from "react-router-dom";

import AppShell from "./components/layout/AppShell";

import MissionControl from "./pages/MissionControl";
import MissionSetup from "./pages/MissionSetup";
import TerrainAnalysis from "./pages/TerrainAnalysis";
import MoonExplorer from "./pages/MoonExplorer";
import LandingSites from "./pages/LandingSites";
import HazardExplorer from "./pages/HazardExplorer";
import MissionReplay from "./pages/MissionReplay";
import MissionReport from "./pages/MissionReport";

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<AppShell />}>
          <Route index element={<MissionControl />} />

          <Route
            path="setup"
            element={<MissionSetup />}
          />

          <Route
            path="terrain"
            element={<TerrainAnalysis />}
          />

          <Route
            path="moon"
            element={<MoonExplorer />}
          />

          <Route
            path="landing-sites"
            element={<LandingSites />}
          />

          <Route
            path="hazards"
            element={<HazardExplorer />}
          />

          <Route
            path="replay"
            element={<MissionReplay />}
          />

          <Route
            path="report"
            element={<MissionReport />}
          />

          <Route
            path="*"
            element={<Navigate to="/" replace />}
          />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;