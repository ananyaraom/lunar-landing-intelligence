import { useRef, useState } from "react";
import { analyzeTerrain } from "../services/api";
import "./LandingSites.css";

function LandingSites() {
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
      setError("Please select a GeoTIFF DEM (.tif or .tiff).");
      return;
    }

    setFile(selectedFile);
  }

  async function runAnalysis() {
    if (!file) {
      setError("Select a GeoTIFF DEM first.");
      return;
    }

    setLoading(true);
    setError("");
    setResult(null);

    try {
      const data = await analyzeTerrain(file);
      setResult(data);
    } catch (err) {
      setError(err?.message || "Landing-site analysis failed.");
    } finally {
      setLoading(false);
    }
  }

  const landing = result?.landing_analysis;
  const zone = landing?.landing_zone;
  const hazard = result?.global_hazard;

  const isSafe = landing?.suitability === "SAFE";
  const isCaution = landing?.suitability === "CAUTION";

  return (
    <section className="landing-sites-page">
      <div className="landing-header">
        <div>
          <div className="landing-eyebrow">
            LANDING INTELLIGENCE
          </div>

          <h1>Landing Sites</h1>

          <p>
            Evaluate the complete terrain and identify the
            most suitable landing region from the uploaded
            lunar DEM.
          </p>
        </div>

        <div className="landing-system-status">
          <span />
          LANDING ENGINE READY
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
        <div className="landing-input-card">
          <div>
            <div className="landing-label">
              MISSION TERRAIN
            </div>

            <h2>Select a DEM for landing-site selection</h2>

            <p>
              The backend will evaluate the complete uploaded
              DEM, calculate global hazard and identify the
              lowest-hazard landing region.
            </p>

            {file && (
              <div className="landing-file">
                <div className="landing-file-icon">DEM</div>

                <div>
                  <strong>{file.name}</strong>
                  <span>
                    {(file.size / 1024 / 1024).toFixed(2)} MB
                  </span>
                </div>
              </div>
            )}

            {error && (
              <div className="landing-error">
                {error}
              </div>
            )}
          </div>

          <div className="landing-input-actions">
            <button
              type="button"
              className="landing-secondary-button"
              onClick={() => fileInputRef.current?.click()}
            >
              SELECT DEM
            </button>

            <button
              type="button"
              className="landing-primary-button"
              disabled={!file || loading}
              onClick={runAnalysis}
            >
              {loading ? "EVALUATING..." : "FIND LANDING SITE"}
            </button>
          </div>
        </div>
      )}

      {result && (
        <>
          <div
            className={`landing-decision-banner ${
              isSafe
                ? "safe"
                : isCaution
                ? "caution"
                : "hazard"
            }`}
          >
            <div>
              <span>LANDING DECISION</span>

              <strong>
                {landing?.decision || "NO DECISION"}
              </strong>

              <small>
                {landing?.reason ||
                  "No landing decision explanation returned."}
              </small>
            </div>

            <div className="landing-decision-status">
              {landing?.suitability || "UNKNOWN"}
            </div>
          </div>

          <div className="landing-zone-layout">
            <div className="landing-zone-card">
              <div className="landing-card-header">
                <div>
                  <span>SELECTED REGION</span>
                  <h2>Recommended Landing Zone</h2>
                </div>

                <div className="landing-zone-badge">
                  {zone?.size_m ?? "—"} m × {zone?.size_m ?? "—"} m
                </div>
              </div>

              <div className="landing-crosshair">
                <div className="crosshair-grid">
                  <div className="crosshair-line horizontal" />
                  <div className="crosshair-line vertical" />

                  <div className="landing-target">
                    <span />
                  </div>

                  <div className="coordinate-label top">
                    ROW
                  </div>

                  <div className="coordinate-label left">
                    COL
                  </div>
                </div>

                <div className="target-caption">
                  <span>LANDING TARGET</span>
                  <strong>
                    1 m GLOBAL ANALYSIS GRID
                  </strong>
                </div>
              </div>

              <div className="landing-coordinate-grid">
                <div>
                  <span>CENTER ROW</span>
                  <strong>
                    {zone?.center_row_1m_grid !== undefined
                      ? Number(zone.center_row_1m_grid).toFixed(1)
                      : "—"}
                  </strong>
                </div>

                <div>
                  <span>CENTER COLUMN</span>
                  <strong>
                    {zone?.center_col_1m_grid !== undefined
                      ? Number(zone.center_col_1m_grid).toFixed(1)
                      : "—"}
                  </strong>
                </div>

                <div>
                  <span>SOURCE ROW</span>
                  <strong>
                    {zone?.source_row !== undefined
                      ? Number(zone.source_row).toFixed(2)
                      : "—"}
                  </strong>
                </div>

                <div>
                  <span>SOURCE COLUMN</span>
                  <strong>
                    {zone?.source_col !== undefined
                      ? Number(zone.source_col).toFixed(2)
                      : "—"}
                  </strong>
                </div>
              </div>
            </div>

            <div className="landing-assessment-card">
              <div className="landing-card-header">
                <div>
                  <span>SITE ASSESSMENT</span>
                  <h2>Terrain Safety</h2>
                </div>
              </div>

              <div className="landing-score">
                <div
                  className={`landing-score-ring ${
                    isSafe
                      ? "ring-safe"
                      : isCaution
                      ? "ring-caution"
                      : "ring-hazard"
                  }`}
                >
                  <strong>
                    {zone?.mean_hazard !== undefined
                      ? Number(zone.mean_hazard).toFixed(3)
                      : "—"}
                  </strong>

                  <span>MEAN HAZARD</span>
                </div>
              </div>

              <div className="landing-stat-list">
                <div>
                  <span>MAX HAZARD</span>
                  <strong>
                    {zone?.max_hazard !== undefined
                      ? Number(zone.max_hazard).toFixed(3)
                      : "—"}
                  </strong>
                </div>

                <div>
                  <span>ZONE SIZE</span>
                  <strong>
                    {zone?.size_m ?? "—"} m
                  </strong>
                </div>

                <div>
                  <span>GLOBAL SAFE AREA</span>
                  <strong>
                    {hazard?.safe_percent !== undefined
                      ? Number(hazard.safe_percent).toFixed(2)
                      : "—"}
                    %
                  </strong>
                </div>

                <div>
                  <span>GLOBAL HAZARD AREA</span>
                  <strong>
                    {hazard?.hazard_percent !== undefined
                      ? Number(hazard.hazard_percent).toFixed(2)
                      : "—"}
                    %
                  </strong>
                </div>
              </div>
            </div>
          </div>

          <div className="landing-summary-card">
            <div>
              <span>MISSION DATASET</span>
              <strong>
                {result?.input?.filename || "—"}
              </strong>
            </div>

            <div>
              <span>DEM SIZE</span>
              <strong>
                {result?.input?.width ?? "—"} ×{" "}
                {result?.input?.height ?? "—"}
              </strong>
            </div>

            <div>
              <span>TILES ANALYZED</span>
              <strong>
                {result?.processing?.tiles_analyzed ?? "—"}
              </strong>
            </div>

            <div>
              <span>CRS</span>
              <strong>
                {result?.input?.crs || "—"}
              </strong>
            </div>
          </div>

          <div className="landing-bottom-actions">
            <button
              type="button"
              className="landing-secondary-button"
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

export default LandingSites;