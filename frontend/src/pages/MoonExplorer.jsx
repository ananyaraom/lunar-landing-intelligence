import { Canvas } from "@react-three/fiber";
import {
  OrbitControls,
  Stars,
  Environment,
  Html,
  useGLTF,
} from "@react-three/drei";
import { Suspense, useState } from "react";

function MoonModel({ onSelect }) {
  const { scene } = useGLTF("/moon/moon.glb");

  return (
    <primitive
      object={scene}
      scale={2.2}
      position={[0, 0, 0]}
      onClick={(event) => {
        event.stopPropagation();

        const point = event.point;

        onSelect({
          latitude: 12.3,
          longitude: 44.8,
          x: point.x,
          y: point.y,
          z: point.z,
          score: 82,
          status: "SAFE",
          slope: 4.2,
          roughness: 18,
          craterRisk: 7,
          illumination: 91,
          reason:
            "Low slope, moderate surface roughness and favorable illumination make this region suitable for landing.",
        });
      }}
    />
  );
}

function LoadingMoon() {
  return (
    <Html center>
      <div className="moon-loading">
        <div className="loading-ring" />
        <div>LOADING LUNAR MODEL</div>
      </div>
    </Html>
  );
}

function HazardPanel({ data, onClose }) {
  if (!data) return null;

  return (
    <div className="hazard-panel">
      <div className="hazard-panel-header">
        <div>
          <div className="panel-eyebrow">SELECTED REGION</div>
          <h2>Lunar Site Assessment</h2>
        </div>

        <button className="close-button" onClick={onClose}>
          ×
        </button>
      </div>

      <div className="site-status">
        <div className="status-dot" />
        <div>
          <span>LANDING STATUS</span>
          <strong>{data.status}</strong>
        </div>
      </div>

      <div className="hazard-score">
        <div>
          <span>LANDING SUITABILITY</span>
          <strong>{data.score}</strong>
          <small>/ 100</small>
        </div>

        <div
          className="score-ring"
          style={{
            "--score": `${data.score * 3.6}deg`,
          }}
        >
          <div>{data.score}</div>
        </div>
      </div>

      <div className="coordinate-grid">
        <div>
          <span>LATITUDE</span>
          <strong>{data.latitude.toFixed(2)}°</strong>
        </div>

        <div>
          <span>LONGITUDE</span>
          <strong>{data.longitude.toFixed(2)}°</strong>
        </div>
      </div>

      <div className="metric-list">
        <Metric label="Slope" value={`${data.slope}°`} />
        <Metric label="Surface roughness" value={`${data.roughness}%`} />
        <Metric label="Crater risk" value={`${data.craterRisk}%`} />
        <Metric label="Illumination" value={`${data.illumination}%`} />
      </div>

      <div className="assessment-reason">
        <div className="panel-eyebrow">AI ASSESSMENT</div>
        <p>{data.reason}</p>
      </div>
    </div>
  );
}

function Metric({ label, value }) {
  return (
    <div className="metric-row">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

export default function MoonExplorer() {
  const [selectedSite, setSelectedSite] = useState(null);

  return (
    <div className="moon-explorer-page">
      <div className="moon-viewer">
        <Canvas
          camera={{
            position: [0, 0, 5],
            fov: 42,
          }}
          dpr={[1, 2]}
        >
          <color attach="background" args={["#03050a"]} />

          <ambientLight intensity={1.4} />

          <directionalLight
            position={[5, 4, 5]}
            intensity={4}
          />

          <directionalLight
            position={[-4, -2, -3]}
            intensity={0.7}
          />

          <Suspense fallback={<LoadingMoon />}>
            <MoonModel onSelect={setSelectedSite} />
            <Environment preset="night" />
          </Suspense>

          <Stars
            radius={80}
            depth={50}
            count={2500}
            factor={2}
            saturation={0}
            fade
            speed={0.3}
          />

          <OrbitControls
            enableRotate
            enableZoom
            enablePan
            minDistance={2.5}
            maxDistance={12}
            rotateSpeed={0.55}
            zoomSpeed={0.8}
            panSpeed={0.5}
          />
        </Canvas>
      </div>

      <div className="moon-overlay">
        <div className="moon-title">
          <div className="panel-eyebrow">ORBITAL VIEW</div>
          <h1>Moon Explorer</h1>
          <p>
            Interactive lunar terrain and landing-site intelligence.
          </p>
        </div>

        <div className="moon-controls">
          <div className="control-card">
            <span>MODEL</span>
            <strong>NASA LUNAR SURFACE</strong>
          </div>

          <div className="control-card">
            <span>INTERACTION</span>
            <strong>ROTATE · ZOOM · PAN</strong>
          </div>
        </div>

        <div className="instruction">
          <span>◉</span>
          Click any lunar region to inspect landing suitability
        </div>
      </div>

      <HazardPanel
        data={selectedSite}
        onClose={() => setSelectedSite(null)}
      />
    </div>
  );
}

useGLTF.preload("/moon/moon.glb");