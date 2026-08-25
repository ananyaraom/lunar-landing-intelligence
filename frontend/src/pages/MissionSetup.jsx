import { useState } from "react";
import { analyzeTerrain } from "../services/api";

export default function MissionSetup() {
  const [file, setFile] = useState(null);
  const [dragging, setDragging] = useState(false);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  function selectFile(selectedFile) {
    setError("");
    setResult(null);

    if (!selectedFile) return;

    const extension =
      selectedFile.name.split(".").pop()?.toLowerCase();

    if (extension !== "tif" && extension !== "tiff") {
      setFile(null);
      setError("Only GeoTIFF DEM files (.tif / .tiff) are supported.");
      return;
    }

    setFile(selectedFile);
  }

  function handleDrop(event) {
    event.preventDefault();
    setDragging(false);
    selectFile(event.dataTransfer.files?.[0]);
  }

  async function runAnalysis() {
    if (!file) {
      setError("Select a GeoTIFF terrain dataset first.");
      return;
    }

    setLoading(true);
    setError("");
    setResult(null);

    try {
      const data = await analyzeTerrain(file);
      setResult(data);
    } catch (err) {
      setError(err.message || "Terrain analysis failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="mission-setup page">

      <div className="page-header">
        <div className="page-eyebrow">
          MISSION INPUT
        </div>

        <h1 className="page-title">
          Mission Setup
        </h1>

        <p className="page-description">
          Configure the lunar terrain dataset and initialize
          the landing-site intelligence pipeline.
        </p>
      </div>

      <div className="setup-layout">

        {/* DATASET CARD */}

        <div className="setup-main-card">

          <div className="setup-card-heading">
            <div>
              <div className="setup-label">
                TERRAIN DATASET
              </div>

              <h2>
                Lunar Digital Elevation Model
              </h2>
            </div>

            <div className="setup-ready">
              SYSTEM READY
            </div>
          </div>

          <label
            className={`terrain-dropzone ${
              dragging ? "dragging" : ""
            }`}
            onDragOver={(event) => {
              event.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={handleDrop}
          >

            <input
              type="file"
              accept=".tif,.tiff"
              onChange={(event) =>
                selectFile(event.target.files?.[0])
              }
            />

            <div className="dropzone-symbol">
              ↑
            </div>

            <strong>
              {file
                ? file.name
                : "DROP LUNAR DEM DATASET"}
            </strong>

            <span>
              {file
                ? `${(file.size / 1024 / 1024).toFixed(2)} MB`
                : "or click anywhere here to select a GeoTIFF"}
            </span>

            <small>
              SOURCE REQUIREMENT • 5 m GEOREFERENCED DEM
            </small>

          </label>

          {error && (
            <div className="setup-error">
              {error}
            </div>
          )}

          <div className="setup-actions">

            <div className="selected-file">
              <span>DATASET</span>

              <strong>
                {file ? file.name : "NO DATASET SELECTED"}
              </strong>
            </div>

            <button
              className="setup-primary-button"
              disabled={!file || loading}
              onClick={runAnalysis}
            >
              {loading
                ? "ANALYZING..."
                : "RUN TERRAIN ANALYSIS"}
            </button>

          </div>

        </div>

        {/* CONFIGURATION CARD */}

        <div className="setup-side-card">

          <div className="setup-label">
            PIPELINE CONFIGURATION
          </div>

          <h2>
            Analysis Parameters
          </h2>

          <div className="setup-parameter">
            <span>SOURCE RESOLUTION</span>
            <strong>5 m</strong>
          </div>

          <div className="setup-parameter">
            <span>OUTPUT RESOLUTION</span>
            <strong>1 m</strong>
          </div>

          <div className="setup-parameter">
            <span>TERRAIN ANALYSIS</span>
            <strong>FULL DEM</strong>
          </div>

          <div className="setup-parameter">
            <span>HAZARD ENGINE</span>
            <strong className="setup-green">
              ENABLED
            </strong>
          </div>

          <div className="setup-parameter">
            <span>LANDING SELECTION</span>
            <strong>
              AUTOMATIC
            </strong>
          </div>

          <div className="pipeline-divider" />

          <div className="setup-label">
            PROCESSING SEQUENCE
          </div>

          <div className="pipeline-step">
            <span>01</span>
            <div>DEM validation</div>
          </div>

          <div className="pipeline-step">
            <span>02</span>
            <div>Terrain tiling</div>
          </div>

          <div className="pipeline-step">
            <span>03</span>
            <div>Slope analysis</div>
          </div>

          <div className="pipeline-step">
            <span>04</span>
            <div>Surface hazard analysis</div>
          </div>

          <div className="pipeline-step">
            <span>05</span>
            <div>Landing-zone selection</div>
          </div>

        </div>

      </div>

      {/* RESULTS */}

      {result && (
        <div className="setup-results">

          <div className="setup-results-header">

            <div>
              <div className="setup-label">
                ANALYSIS COMPLETE
              </div>

              <h2>
                Terrain Intelligence Ready
              </h2>
            </div>

            <div className="setup-ready">
              COMPLETE
            </div>

          </div>

          <div className="result-metrics">

            <div>
              <span>DEM DIMENSIONS</span>
              <strong>
                {result.input?.width} × {result.input?.height}
              </strong>
            </div>

            <div>
              <span>TILES ANALYZED</span>
              <strong>
                {result.processing?.tiles_analyzed ?? "—"}
              </strong>
            </div>

            <div>
              <span>SAFE AREA</span>
              <strong>
                {result.global_hazard?.safe_percent ?? "—"}%
              </strong>
            </div>

            <div>
              <span>CAUTION AREA</span>
              <strong>
                {result.global_hazard?.caution_percent ?? "—"}%
              </strong>
            </div>

            <div>
              <span>HAZARD AREA</span>
              <strong>
                {result.global_hazard?.hazard_percent ?? "—"}%
              </strong>
            </div>

            <div>
              <span>LANDING DECISION</span>
              <strong>
                {result.landing_analysis?.decision ?? "—"}
              </strong>
            </div>

          </div>

        </div>
      )}

    </section>
  );
}