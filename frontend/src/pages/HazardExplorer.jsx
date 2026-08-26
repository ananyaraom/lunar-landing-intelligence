import { useRef, useState } from "react";
import { analyzeTerrain } from "../services/api";
import "./HazardExplorer.css";

function HazardBar({ label, value, type }) {
  const percentage = Number(value) || 0;

  return (
    <div className="hazard-bar-row">
      <div className="hazard-bar-header">
        <span>{label}</span>
        <strong>{percentage.toFixed(2)}%</strong>
      </div>

      <div className="hazard-bar-track">
        <div
          className={`hazard-bar-fill ${type}`}
          style={{
            width: `${Math.min(Math.max(percentage, 0), 100)}%`,
          }}
        />
      </div>
    </div>
  );
}

function HazardExplorer() {
  const fileInputRef = useRef(null);

  const [file, setFile] = useState(null);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  function handleFileChange(event) {
    const selectedFile = event.target.files?.[0];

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

    if (extension !== "tif" && extension !== "tiff") {
      setFile(null);
      setError(
        "Please select a GeoTIFF DEM (.tif or .tiff)."
      );
      return;
    }

    setFile(selectedFile);
  }

  async function runAnalysis() {
    if (!file) {
      setError("Please select a GeoTIFF DEM first.");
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
          "Hazard analysis failed."
      );
    } finally {
      setLoading(false);
    }
  }

  const hazard = result?.global_hazard;
  const landing = result?.landing_analysis;
  const zone = landing?.landing_zone;
  const processing = result?.processing;
  const input = result?.input;

  return (
    <section className="hazard-explorer-page">
      <div className="hazard-header">
        <div>
          <div className="hazard-eyebrow">
            RISK ANALYSIS
          </div>

          <h1>Hazard Explorer</h1>

          <p>
            Explore explainable terrain hazard
            regions, safety distribution and
            landing recommendations generated
            from the complete lunar DEM.
          </p>
        </div>

        <div className="hazard-status">
          <span />
          HAZARD ENGINE READY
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
        <div className="hazard-upload-card">
          <div>
            <div className="hazard-section-label">
              TERRAIN INPUT
            </div>

            <h2>
              Load a lunar terrain dataset
            </h2>

            <p>
              Upload the 5 m GeoTIFF DEM to
              calculate the global terrain
              hazard distribution.
            </p>

            {file && (
              <div className="hazard-selected-file">
                <div className="hazard-file-icon">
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
              <div className="hazard-error">
                {error}
              </div>
            )}
          </div>

          <div className="hazard-upload-actions">
            <button
              type="button"
              className="hazard-secondary-button"
              onClick={() =>
                fileInputRef.current?.click()
              }
            >
              SELECT DEM
            </button>

            <button
              type="button"
              className="hazard-primary-button"
              disabled={!file || loading}
              onClick={runAnalysis}
            >
              {loading
                ? "ANALYZING..."
                : "EXPLORE HAZARD"}
            </button>
          </div>
        </div>
      )}

      {result && (
        <>
          <div className="hazard-overview-grid">
            <div className="hazard-overview-card safe-card">
              <span>SAFE TERRAIN</span>

              <strong>
                {hazard?.safe_percent !==
                undefined
                  ? Number(
                      hazard.safe_percent
                    ).toFixed(2)
                  : "—"}
                %
              </strong>

              <small>
                {hazard?.safe_pixels ??
                  "—"}{" "}
                pixels
              </small>
            </div>

            <div className="hazard-overview-card caution-card">
              <span>CAUTION TERRAIN</span>

              <strong>
                {hazard?.caution_percent !==
                undefined
                  ? Number(
                      hazard.caution_percent
                    ).toFixed(2)
                  : "—"}
                %
              </strong>

              <small>
                {hazard?.caution_pixels ??
                  "—"}{" "}
                pixels
              </small>
            </div>

            <div className="hazard-overview-card danger-card">
              <span>HAZARD TERRAIN</span>

              <strong>
                {hazard?.hazard_percent !==
                undefined
                  ? Number(
                      hazard.hazard_percent
                    ).toFixed(2)
                  : "—"}
                %
              </strong>

              <small>
                {hazard?.hazard_pixels ??
                  "—"}{" "}
                pixels
              </small>
            </div>

            <div className="hazard-overview-card">
              <span>MEAN HAZARD</span>

              <strong>
                {hazard?.mean !== undefined
                  ? Number(
                      hazard.mean
                    ).toFixed(3)
                  : "—"}
              </strong>

              <small>
                Maximum{" "}
                {hazard?.maximum !==
                undefined
                  ? Number(
                      hazard.maximum
                    ).toFixed(3)
                  : "—"}
              </small>
            </div>
          </div>

          <div className="hazard-main-grid">
            <div className="hazard-panel">
              <div className="hazard-panel-header">
                <div>
                  <span>
                    GLOBAL DISTRIBUTION
                  </span>

                  <h2>
                    Terrain Safety Breakdown
                  </h2>
                </div>

                <div className="grid-size">
                  {processing?.global_grid?.[0] ??
                    "—"}{" "}
                  ×{" "}
                  {processing?.global_grid?.[1] ??
                    "—"}
                </div>
              </div>

              <div className="hazard-bars">
                <HazardBar
                  label="SAFE"
                  value={hazard?.safe_percent}
                  type="safe"
                />

                <HazardBar
                  label="CAUTION"
                  value={hazard?.caution_percent}
                  type="caution"
                />

                <HazardBar
                  label="HAZARD"
                  value={hazard?.hazard_percent}
                  type="hazard"
                />
              </div>

              <div className="hazard-legend">
                <div>
                  <i className="legend-safe" />
                  <span>Low terrain risk</span>
                </div>

                <div>
                  <i className="legend-caution" />
                  <span>Review required</span>
                </div>

                <div>
                  <i className="legend-hazard" />
                  <span>Landing risk</span>
                </div>
              </div>
            </div>

            <div className="hazard-panel">
              <div className="hazard-panel-header">
                <div>
                  <span>
                    LANDING RECOMMENDATION
                  </span>

                  <h2>
                    Selected Safe Region
                  </h2>
                </div>

                <div
                  className={`hazard-decision ${
                    landing?.suitability ===
                    "SAFE"
                      ? "safe"
                      : landing?.suitability ===
                        "CAUTION"
                      ? "caution"
                      : "danger"
                  }`}
                >
                  {landing?.decision ??
                    "—"}
                </div>
              </div>

              <div className="recommendation-status">
                <span>SUITABILITY</span>

                <strong>
                  {landing?.suitability ??
                    "—"}
                </strong>
              </div>

              <div className="recommendation-grid">
                <div>
                  <span>ZONE SIZE</span>

                  <strong>
                    {zone?.size_m ??
                      "—"}{" "}
                    m
                  </strong>
                </div>

                <div>
                  <span>MEAN HAZARD</span>

                  <strong>
                    {zone?.mean_hazard !==
                    undefined
                      ? Number(
                          zone.mean_hazard
                        ).toFixed(3)
                      : "—"}
                  </strong>
                </div>

                <div>
                  <span>MAX HAZARD</span>

                  <strong>
                    {zone?.max_hazard !==
                    undefined
                      ? Number(
                          zone.max_hazard
                        ).toFixed(3)
                      : "—"}
                  </strong>
                </div>

                <div>
                  <span>CENTER</span>

                  <strong>
                    {zone?.center_row_1m_grid !==
                    undefined
                      ? Number(
                          zone.center_row_1m_grid
                        ).toFixed(1)
                      : "—"}
                    {" / "}
                    {zone?.center_col_1m_grid !==
                    undefined
                      ? Number(
                          zone.center_col_1m_grid
                        ).toFixed(1)
                      : "—"}
                  </strong>
                </div>
              </div>

              <div className="recommendation-reason">
                <span>WHY THIS REGION?</span>

                <p>
                  {landing?.reason ||
                    "No explanation returned."}
                </p>
              </div>
            </div>
          </div>

          <div className="hazard-analysis-panel">
            <div>
              <span>EXPLAINABLE ANALYSIS</span>

              <h2>
                Hazard Interpretation
              </h2>
            </div>

            <div className="interpretation-grid">
              <div>
                <strong>
                  {hazard?.safe_percent !==
                  undefined
                    ? Number(
                        hazard.safe_percent
                      ).toFixed(1)
                    : "—"}
                  %
                </strong>

                <p>
                  of the analyzed global
                  grid is classified as
                  safe terrain.
                </p>
              </div>

              <div>
                <strong>
                  {hazard?.caution_percent !==
                  undefined
                    ? Number(
                        hazard.caution_percent
                      ).toFixed(1)
                    : "—"}
                  %
                </strong>

                <p>
                  requires caution during
                  landing-site evaluation.
                </p>
              </div>

              <div>
                <strong>
                  {hazard?.hazard_percent !==
                  undefined
                    ? Number(
                        hazard.hazard_percent
                      ).toFixed(1)
                    : "—"}
                  %
                </strong>

                <p>
                  is classified as elevated
                  landing hazard.
                </p>
              </div>
            </div>
          </div>

          <div className="hazard-dataset-footer">
            <div>
              <span>DATASET</span>
              <strong>
                {input?.filename || "—"}
              </strong>
            </div>

            <div>
              <span>DEM</span>
              <strong>
                {input?.width ?? "—"} ×{" "}
                {input?.height ?? "—"}
              </strong>
            </div>

            <div>
              <span>TILES</span>
              <strong>
                {processing?.tiles_analyzed ??
                  "—"}
              </strong>
            </div>

            <div>
              <span>RESOLUTION</span>
              <strong>
                {processing?.source_gsd_m ??
                  "—"}{" "}
                m →{" "}
                {processing?.output_gsd_m ??
                  "—"}{" "}
                m
              </strong>
            </div>
          </div>

          <div className="hazard-bottom-actions">
            <button
              type="button"
              className="hazard-secondary-button"
              onClick={() => {
                setResult(null);
                setFile(null);
                setError("");
              }}
            >
              EXPLORE ANOTHER DEM
            </button>
          </div>
        </>
      )}
    </section>
  );
}

export default HazardExplorer;