import { Canvas } from "@react-three/fiber";
import {
  OrbitControls,
  Stars,
  Environment,
  Html,
  useGLTF,
} from "@react-three/drei";
import { Suspense, useState } from "react";

/* =========================================================
   LUNAR TERRAIN ANALYSIS
   ========================================================= */

function analyzeLunarRegion(point) {
  const radius = Math.sqrt(
    point.x * point.x +
      point.y * point.y +
      point.z * point.z
  );

  if (!radius) {
    return null;
  }

  const x = point.x / radius;
  const y = point.y / radius;
  const z = point.z / radius;

  /*
   * Convert clicked 3D position into approximate
   * lunar latitude and longitude.
   */
  const latitude =
    (Math.asin(
      Math.max(-1, Math.min(1, y))
    ) *
      180) /
    Math.PI;

  const longitude =
    (Math.atan2(z, x) * 180) /
    Math.PI;

  /*
   * Deterministic terrain variation.
   *
   * IMPORTANT:
   * This is a prototype calculation.
   * Later this will be replaced by the actual
   * lunar DEM / terrain-processing backend.
   */
  const terrainWave =
    Math.sin(latitude * 0.17) * 0.5 +
    Math.cos(longitude * 0.11) * 0.3 +
    Math.sin((latitude + longitude) * 0.07) *
      0.2;

  const craterWave =
    Math.sin(longitude * 0.31) * 0.5 +
    Math.cos(latitude * 0.23) * 0.5;

  const illuminationWave =
    Math.cos(longitude * 0.08) * 0.5 +
    Math.sin(latitude * 0.12) * 0.5;

  /* -------------------------
     Terrain metrics
     ------------------------- */

  const slope = Math.min(
    22,
    Math.max(
      1.2,
      7.5 +
        terrainWave * 7 +
        Math.abs(latitude) * 0.035
    )
  );

  const roughness = Math.min(
    96,
    Math.max(
      5,
      42 +
        terrainWave * 30 +
        craterWave * 18
    )
  );

  const craterRisk = Math.min(
    95,
    Math.max(
      3,
      38 +
        craterWave * 35 +
        Math.abs(
          Math.sin(longitude * 0.18)
        ) *
          18
    )
  );

  const illumination = Math.min(
    99,
    Math.max(
      35,
      76 +
        illuminationWave * 22 -
        Math.abs(latitude) * 0.08
    )
  );

  /* -------------------------
     Landing suitability
     ------------------------- */

  const slopeScore = Math.max(
    0,
    100 - slope * 4.2
  );

  const roughnessScore =
    100 - roughness;

  const craterScore =
    100 - craterRisk;

  const illuminationScore =
    illumination;

  const score = Math.round(
    slopeScore * 0.35 +
      roughnessScore * 0.25 +
      craterScore * 0.25 +
      illuminationScore * 0.15
  );

  /* -------------------------
     Status
     ------------------------- */

  let status;

  if (score >= 70) {
    status = "SAFE";
  } else if (score >= 45) {
    status = "CAUTION";
  } else {
    status = "HAZARDOUS";
  }

  /* -------------------------
     Explanation
     ------------------------- */

  let reason;

  if (status === "SAFE") {
    reason =
      "Low terrain slope, manageable surface roughness and acceptable crater exposure indicate favorable conditions for a landing operation.";
  } else if (status === "CAUTION") {
    if (slope > 10) {
      reason =
        "Terrain slope is elevated in this region. A landing may be possible, but descent trajectory and touchdown stability require additional analysis.";
    } else if (craterRisk > 55) {
      reason =
        "The region contains increased crater exposure. A suitable touchdown zone may exist, but local obstacle avoidance is recommended.";
    } else if (roughness > 55) {
      reason =
        "Surface roughness is higher than the preferred landing threshold. Detailed terrain resolution should be used before committing to touchdown.";
    } else {
      reason =
        "The region has mixed terrain characteristics. Further high-resolution analysis is recommended before landing.";
    }
  } else {
    reason =
      "Multiple terrain hazards are present. High slope, roughness or crater exposure makes this region unsuitable for a direct landing approach.";
  }

  return {
    latitude,
    longitude,
    score,
    status,
    slope: Number(slope.toFixed(1)),
    roughness: Math.round(roughness),
    craterRisk: Math.round(craterRisk),
    illumination: Math.round(illumination),
    reason,
  };
}

/* =========================================================
   MOON MODEL
   ========================================================= */

function MoonModel({ onSelect }) {
  const { scene } = useGLTF(
    "/moon/moon.glb"
  );

  return (
    <primitive
      object={scene}
      scale={2.2}
      position={[0, 0, 0]}
      onClick={(event) => {
        event.stopPropagation();

        const analysis =
          analyzeLunarRegion(event.point);

        if (analysis) {
          onSelect(analysis);
        }
      }}
    />
  );
}

/* =========================================================
   LOADING
   ========================================================= */

function LoadingMoon() {
  return (
    <Html center>
      <div className="moon-loading">
        <div className="loading-ring" />
        <div>
          LOADING LUNAR MODEL
        </div>
      </div>
    </Html>
  );
}

/* =========================================================
   METRIC
   ========================================================= */

function Metric({ label, value }) {
  return (
    <div className="metric-row">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

/* =========================================================
   HAZARD PANEL
   ========================================================= */

function HazardPanel({
  data,
  onClose,
}) {
  if (!data) {
    return null;
  }

  const statusClass =
    data.status === "SAFE"
      ? ""
      : data.status === "CAUTION"
        ? "moderate"
        : "hazardous";

  return (
    <div className="hazard-panel">

      {/* HEADER */}

      <div className="hazard-panel-header">

        <div>

          <div className="panel-eyebrow">
            SELECTED REGION
          </div>

          <h2>
            Lunar Site Assessment
          </h2>

        </div>

        <button
          className="close-button"
          onClick={onClose}
          aria-label="Close assessment"
        >
          ×
        </button>

      </div>

      {/* STATUS */}

      <div
        className={`site-status ${statusClass}`}
      >

        <div className="status-dot" />

        <div>

          <span>
            LANDING STATUS
          </span>

          <strong>
            {data.status}
          </strong>

        </div>

      </div>

      {/* SCORE */}

      <div className="hazard-score">

        <div>

          <span>
            LANDING SUITABILITY
          </span>

          <strong>
            {data.score}
          </strong>

          <small>
            / 100
          </small>

        </div>

        <div
          className={`score-ring ${statusClass}`}
          style={{
            "--score": `${data.score * 3.6}deg`,
          }}
        >
          <div>
            {data.score}
          </div>
        </div>

      </div>

      {/* COORDINATES */}

      <div className="coordinate-grid">

        <div>

          <span>
            LATITUDE
          </span>

          <strong>
            {data.latitude.toFixed(2)}°
          </strong>

        </div>

        <div>

          <span>
            LONGITUDE
          </span>

          <strong>
            {data.longitude.toFixed(2)}°
          </strong>

        </div>

      </div>

      {/* TERRAIN METRICS */}

      <div className="metric-list">

        <Metric
          label="Slope"
          value={`${data.slope}°`}
        />

        <Metric
          label="Surface roughness"
          value={`${data.roughness}%`}
        />

        <Metric
          label="Crater risk"
          value={`${data.craterRisk}%`}
        />

        <Metric
          label="Illumination"
          value={`${data.illumination}%`}
        />

      </div>

      {/* EXPLANATION */}

      <div className="assessment-reason">

        <div className="panel-eyebrow">
          AI TERRAIN ASSESSMENT
        </div>

        <p>
          {data.reason}
        </p>

      </div>

      <div className="assessment-note">
        TERRAIN ANALYSIS • LOCATION SPECIFIC
      </div>

    </div>
  );
}

/* =========================================================
   MAIN PAGE
   ========================================================= */

export default function MoonExplorer() {

  const [
    selectedSite,
    setSelectedSite,
  ] = useState(null);

  return (
    <div className="moon-explorer-page">

      {/* ===================================================
          3D MOON
          =================================================== */}

      <div className="moon-viewer">

        <Canvas
          camera={{
            position: [0, 0, 5],
            fov: 42,
          }}
          dpr={[1, 2]}
        >

          <color
            attach="background"
            args={["#03050a"]}
          />

          <ambientLight
            intensity={1.4}
          />

          <directionalLight
            position={[5, 4, 5]}
            intensity={4}
          />

          <directionalLight
            position={[-4, -2, -3]}
            intensity={0.7}
          />

          <Suspense
            fallback={
              <LoadingMoon />
            }
          >

            <MoonModel
              onSelect={setSelectedSite}
            />

            <Environment
              preset="night"
            />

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

      {/* ===================================================
          OVERLAY
          =================================================== */}

      <div className="moon-overlay">

        <div className="moon-title">

          <div className="panel-eyebrow">
            ORBITAL VIEW
          </div>

          <h1>
            Moon Explorer
          </h1>

          <p>
            Interactive lunar terrain and
            landing-site intelligence.
          </p>

        </div>

        <div className="moon-controls">

          <div className="control-card">

            <span>
              MODEL
            </span>

            <strong>
              NASA LUNAR SURFACE
            </strong>

          </div>

          <div className="control-card">

            <span>
              INTERACTION
            </span>

            <strong>
              ROTATE • ZOOM • PAN
            </strong>

          </div>

        </div>

        <div className="instruction">

          <span>
            ●
          </span>

          Click any lunar region to inspect
          landing suitability

        </div>

      </div>

      {/* ===================================================
          SITE ASSESSMENT
          =================================================== */}

      <HazardPanel
        data={selectedSite}
        onClose={() =>
          setSelectedSite(null)
        }
      />

    </div>
  );
}

/* =========================================================
   PRELOAD
   ========================================================= */

useGLTF.preload(
  "/moon/moon.glb"
);