import { useRef, useState } from "react";
import { analyzeTerrain } from "../services/api";
import "./TerrainAnalysis.css";

function MetricCard({ label, value, unit, className = "" }) {
  return (
    <div className={`terrain-metric ${className}`}>
      <span className="terrain-metric-label">{label}</span>
      <strong className="terrain-metric-value">
        {value}
        {unit && (
          <small>{unit}</small>
        )}
      </strong>
    </div>
  );
}

function PercentageBar({
  label,
  value,
  type,
}) {
  const safeValue = Number.isFinite(Number(value))
    ? Number(value)
    : 0;

  return (
    <div className="percentage-row">
      <div className="percentage-header">
        <span>{label}</span>
        <strong>{safeValue.toFixed(2)}%</strong>
      </div>

      <div className="percentage-track">
        <div
          className={`percentage-fill ${type}`}
          style={{
            width: `${Math.min(
              Math.max(safeValue, 0),
              100
            )}%`,
          }}
        />
      </div>
    </div>
  );
}

function TerrainAnalysis() {
  const fileInputRef = useRef(null);

  const [file, setFile] = useState(null);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  function handleFileChange(event) {
    const selectedFile =
      event.target.files?.[0];

    setError("");
    setResult(null);

    if (!selectedFile) {
      setFile(null);
      return;
    }

    const extension = selectedFile.name
      .split(".")
      .pop()
      ?.toLowerCase();

    if (
      extension !== "tif" &&
      extension !== "tiff"
    ) {
      setFile(null);
      setError(
        "Please select a GeoTIFF DEM (.tif or .tiff)."
      );
      return;
    }

    setFile(selectedFile);
  }

  function openFilePicker() {
    fileInputRef.current?.click();
  }

  async function runAnalysis() {
    if (!file) {
      setError(
        "Please select a GeoTIFF DEM first."
      );
      return;
    }

    setLoading(true);
    setError("");
    setResult(null);

    try {
      const data = await analyzeTerrain(file);
      setResult(data);
    } catch (err) {
      setError(
        err?.message ||
          "Terrain analysis failed."
      );
    } finally {
      setLoading(false);
    }
  }

  const input = result?.input;
  const processing = result?.processing;
  const hazard = result?.global_hazard;
  const landing = result?.landing_analysis;
  const statistics =
    result?.terrain_statistics;

  return (
    <section className="terrain-analysis-page">
      <div className="terrain-analysis-header">
        <div>
          <div className="terrain-eyebrow">
            ANALYSIS ENGINE
          </div>

          <h1>
            Terrain Analysis
          </h1>

          <p>
            Terrain, slope, roughness,
            hazard and landing-zone
            analysis from the uploaded
            lunar DEM.
          </p>
        </div>

        <div className="terrain-status">
          <span className="status-dot" />
          ANALYSIS ENGINE READY
        </div>
      </div>

      <input
        ref={fileInputRef}
        type="file"
        accept=".tif,.tiff,image/tiff"
        onChange={handleFileChange}
        style={{ display: "none" }}
      />

      {!result && (
        <div className="terrain-upload-card">
          <div className="upload-card-left">
            <div className="terrain-section-label">
              TERRAIN DATASET
            </div>

            <h2>
              Lunar Digital Elevation Model
            </h2>

            <p>
              Select a 5 m georeferenced
              GeoTIFF DEM to run the complete
              terrain intelligence pipeline.
            </p>

            {file && (
              <div className="selected-terrain-file">
                <div className="file-icon">
                  DEM
                </div>

                <div>
                  <strong>
                    {file.name}
                  </strong>

                  <span>
                    {(
                      file.size /
                      1024 /
                      1024
                    ).toFixed(2)}{" "}
                    MB
                  </span>
                </div>
              </div>
            )}

            {error && (
              <div className="terrain-error">
                {error}
              </div>
            )}
          </div>

          <div className="upload-card-actions">
            <button
              type="button"
              className="terrain-secondary-button"
              onClick={openFilePicker}
            >
              SELECT DEM
            </button>

            <button
              type="button"
              className="terrain-primary-button"
              disabled={!file || loading}
              onClick={runAnalysis}
            >
              {loading
                ? "ANALYZING..."
                : "RUN ANALYSIS"}
            </button>
          </div>
        </div>
      )}

      {result && (
        <>
          <div className="analysis-complete-banner">
            <div>
              <span>
                ANALYSIS COMPLETE
              </span>

              <strong>
                Terrain Intelligence Ready
              </strong>

              <small>
                {input?.filename}
              </small>
            </div>

            <div className="complete-badge">
              COMPLETE
            </div>
          </div>

          <div className="terrain-grid">
            <MetricCard
              label="DEM WIDTH"
              value={input?.width ?? "—"}
              unit="px"
            />

            <MetricCard
              label="DEM HEIGHT"
              value={input?.height ?? "—"}
              unit="px"
            />

            <MetricCard
              label="SOURCE GSD"
              value={
                processing?.source_gsd_m ?? "—"
              }
              unit="m"
            />

            <MetricCard
              label="OUTPUT GSD"
              value={
                processing?.output_gsd_m ?? "—"
              }
              unit="m"
            />

            <MetricCard
              label="TILES ANALYZED"
              value={
                processing?.tiles_analyzed ?? "—"
              }
            />

            <MetricCard
              label="ELEVATION MIN"
              value={
                statistics?.elevation_min !==
                undefined
                  ? statistics.elevation_min.toFixed(
                      2
                    )
                  : "—"
              }
              unit="m"
            />

            <MetricCard
              label="ELEVATION MAX"
              value={
                statistics?.elevation_max !==
                undefined
                  ? statistics.elevation_max.toFixed(
                      2
                    )
                  : "—"
              }
              unit="m"
            />

            <MetricCard
              label="MEAN HAZARD"
              value={
                hazard?.mean !== undefined
                  ? Number(
                      hazard.mean
                    ).toFixed(3)
                  : "—"
              }
            />
          </div>

          <div className="terrain-main-grid">
            <div className="terrain-panel">
              <div className="terrain-panel-header">
                <div>
                  <span>
                    HAZARD DISTRIBUTION
                  </span>

                  <h2>
                    Surface Safety Assessment
                  </h2>
                </div>
              </div>

              <div className="hazard-bars">
                <PercentageBar
                  label="SAFE TERRAIN"
                  value={
                    hazard?.safe_percent
                  }
                  type="safe"
                />

                <PercentageBar
                  label="CAUTION TERRAIN"
                  value={
                    hazard?.caution_percent
                  }
                  type="caution"
                />

                <PercentageBar
                  label="HAZARD TERRAIN"
                  value={
                    hazard?.hazard_percent
                  }
                  type="hazard"
                />
              </div>

              <div className="hazard-count-grid">
                <div>
                  <span>SAFE PIXELS</span>
                  <strong>
                    {hazard?.safe_pixels ??
                      "—"}
                  </strong>
                </div>

                <div>
                  <span>CAUTION PIXELS</span>
                  <strong>
                    {hazard?.caution_pixels ??
                      "—"}
                  </strong>
                </div>

                <div>
                  <span>HAZARD PIXELS</span>
                  <strong>
                    {hazard?.hazard_pixels ??
                      "—"}
                  </strong>
                </div>

                <div>
                  <span>MAX HAZARD</span>
                  <strong>
                    {hazard?.maximum !==
                    undefined
                      ? Number(
                          hazard.maximum
                        ).toFixed(3)
                      : "—"}
                  </strong>
                </div>
              </div>
            </div>

            <div className="terrain-panel">
              <div className="terrain-panel-header">
                <div>
                  <span>
                    LANDING ASSESSMENT
                  </span>

                  <h2>
                    Recommended Landing Zone
                  </h2>
                </div>

                <div
                  className={`decision-badge ${
                    landing?.suitability ===
                    "SAFE"
                      ? "decision-safe"
                      : landing?.suitability ===
                        "CAUTION"
                      ? "decision-caution"
                      : "decision-hazard"
                  }`}
                >
                  {landing?.decision ??
                    "—"}
                </div>
              </div>

              <div className="landing-result">
                <div className="landing-status">
                  <span>
                    SUITABILITY
                  </span>

                  <strong>
                    {landing?.suitability ??
                      "—"}
                  </strong>
                </div>

                <div className="landing-grid">
                  <div>
                    <span>
                      CENTER ROW
                    </span>

                    <strong>
                      {landing?.landing_zone
                        ?.center_row_1m_grid !==
                      undefined
                        ? Number(
                            landing
                              .landing_zone
                              .center_row_1m_grid
                          ).toFixed(1)
                        : "—"}
                    </strong>
                  </div>

                  <div>
                    <span>
                      CENTER COLUMN
                    </span>

                    <strong>
                      {landing?.landing_zone
                        ?.center_col_1m_grid !==
                      undefined
                        ? Number(
                            landing
                              .landing_zone
                              .center_col_1m_grid
                          ).toFixed(1)
                        : "—"}
                    </strong>
                  </div>

                  <div>
                    <span>
                      ZONE SIZE
                    </span>

                    <strong>
                      {landing?.landing_zone
                        ?.size_m ?? "—"}{" "}
                      m
                    </strong>
                  </div>

                  <div>
                    <span>
                      MEAN HAZARD
                    </span>

                    <strong>
                      {landing?.landing_zone
                        ?.mean_hazard !==
                      undefined
                        ? Number(
                            landing
                              .landing_zone
                              .mean_hazard
                          ).toFixed(3)
                        : "—"}
                    </strong>
                  </div>

                  <div>
                    <span>
                      MAX HAZARD
                    </span>

                    <strong>
                      {landing?.landing_zone
                        ?.max_hazard !==
                      undefined
                        ? Number(
                            landing
                              .landing_zone
                              .max_hazard
                          ).toFixed(3)
                        : "—"}
                    </strong>
                  </div>
                </div>

                <div className="landing-reason">
                  <span>
                    DECISION BASIS
                  </span>

                  <p>
                    {landing?.reason ??
                      "No decision explanation returned."}
                  </p>
                </div>
              </div>
            </div>
          </div>

          <div className="terrain-processing-panel">
            <div>
              <span>
                PROCESSING PIPELINE
              </span>

              <h2>
                Terrain Intelligence Sequence
              </h2>
            </div>

            <div className="processing-steps">
              <div className="processing-step complete">
                <strong>01</strong>
                <span>
                  DEM VALIDATION
                </span>
              </div>

              <div className="processing-step complete">
                <strong>02</strong>
                <span>
                  TERRAIN TILING
                </span>
              </div>

              <div className="processing-step complete">
                <strong>03</strong>
                <span>
                  SLOPE ANALYSIS
                </span>
              </div>

              <div className="processing-step complete">
                <strong>04</strong>
                <span>
                  SURFACE HAZARD
                </span>
              </div>

              <div className="processing-step complete">
                <strong>05</strong>
                <span>
                  LANDING SELECTION
                </span>
              </div>
            </div>
          </div>

          <div className="terrain-bottom-actions">
            <button
              type="button"
              className="terrain-secondary-button"
              onClick={() => {
                setResult(null);
                setFile(null);
                setError("");
              }}
            >
              ANALYZE ANOTHER DEM
            </button>
          </div>
        </>
      )}
    </section>
  );
}

export default TerrainAnalysis;