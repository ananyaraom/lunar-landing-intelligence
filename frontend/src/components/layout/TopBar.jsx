import { Activity, Radio, Clock3 } from "lucide-react";

function TopBar() {
  return (
    <header className="topbar">
      <div className="topbar-left">
        <div className="topbar-kicker">
          <span className="topbar-kicker-dot" />
          LUNAR TERRAIN INTELLIGENCE SYSTEM
        </div>

        <div className="topbar-title">
          Mission Operations
        </div>
      </div>

      <div className="topbar-right">
        <div className="topbar-indicator">
          <Activity size={15} />
          <span>ANALYSIS ENGINE</span>
          <strong>READY</strong>
        </div>

        <div className="topbar-indicator">
          <Radio size={15} />
          <span>DATA LINK</span>
          <strong>LOCAL</strong>
        </div>

        <div className="topbar-indicator">
          <Clock3 size={15} />
          <span>MISSION</span>
          <strong>LLI-001</strong>
        </div>
      </div>
    </header>
  );
}

export default TopBar;