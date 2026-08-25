import { NavLink } from "react-router-dom";
import {
  LayoutDashboard,
  Upload,
  Mountain,
  Moon,
  MapPinned,
  TriangleAlert,
  Play,
  FileText,
  CircleDot,
} from "lucide-react";

const missionItems = [
  {
    label: "Mission Control",
    path: "/",
    icon: LayoutDashboard,
  },
  {
    label: "Mission Setup",
    path: "/setup",
    icon: Upload,
  },
];

const analysisItems = [
  {
    label: "Terrain Analysis",
    path: "/terrain",
    icon: Mountain,
  },
  {
    label: "Moon Explorer",
    path: "/moon",
    icon: Moon,
  },
  {
    label: "Landing Sites",
    path: "/landing-sites",
    icon: MapPinned,
  },
  {
    label: "Hazard Explorer",
    path: "/hazards",
    icon: TriangleAlert,
  },
];

const outputItems = [
  {
    label: "Mission Replay",
    path: "/replay",
    icon: Play,
  },
  {
    label: "Mission Report",
    path: "/report",
    icon: FileText,
  },
];

function NavigationItem({ item }) {
  const Icon = item.icon;

  return (
    <NavLink
      to={item.path}
      end={item.path === "/"}
      className={({ isActive }) =>
        `sidebar-link ${isActive ? "active" : ""}`
      }
    >
      <Icon size={17} strokeWidth={1.8} />
      <span>{item.label}</span>
    </NavLink>
  );
}

function SidebarSection({ title, items }) {
  return (
    <section className="sidebar-section">
      <div className="sidebar-section-title">{title}</div>

      <div className="sidebar-links">
        {items.map((item) => (
          <NavigationItem key={item.path} item={item} />
        ))}
      </div>
    </section>
  );
}

function Sidebar() {
  return (
    <aside className="sidebar">
      <div className="sidebar-brand">
        <div className="brand-mark">
          <CircleDot size={21} strokeWidth={1.7} />
        </div>

        <div>
          <div className="brand-title">LUNAR</div>
          <div className="brand-subtitle">
            LANDING INTELLIGENCE
          </div>
        </div>
      </div>

      <div className="mission-status">
        <span className="status-dot" />

        <div>
          <div className="status-label">MISSION SYSTEM</div>
          <div className="status-value">ONLINE</div>
        </div>
      </div>

      <nav className="sidebar-navigation">
        <SidebarSection
          title="MISSION"
          items={missionItems}
        />

        <SidebarSection
          title="ANALYSIS"
          items={analysisItems}
        />

        <SidebarSection
          title="OUTPUT"
          items={outputItems}
        />
      </nav>

      <div className="sidebar-footer">
        <div className="sidebar-footer-line" />

        <div className="system-version">
          <span>LLI CORE</span>
          <span>v3.0.0</span>
        </div>

        <div className="system-version">
          <span>PIPELINE</span>
          <span className="online-text">READY</span>
        </div>
      </div>
    </aside>
  );
}

export default Sidebar;