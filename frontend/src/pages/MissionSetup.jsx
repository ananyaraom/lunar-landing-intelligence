import { useRef, useState } from "react";
import { analyzeTerrain } from "../services/api";
import "./MissionSetup.css";

export default function MissionSetup() {
  const fileInputRef = useRef(null);

  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  function selectFile(selectedFile) {
    setError("");
    setResult(null);

    if (!selectedFile) {
      return;
    }

    const extension = selectedFile.name
      .split(".")
      .pop()
      ?.toLowerCase();

    if (extension !== "tif" && extension !== "tiff") {
      setFile(null);
      setError(
        "Unsupported file. Please select a .tif or .tiff GeoTIFF DEM."
      );
      return;
    }

    setFile(selectedFile);
  }

  function openFilePicker() {
    fileInputRef.current?.click();
  }

  function handleFileChange(event) {
    const selectedFile = event.target.files?.[0];
    selectFile(selectedFile);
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
        err?.message || "Terrain analysis failed."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="mission-setup page">

      <input
        ref={fileInputRef}
        type="file"
        accept=".tif,.tiff,image/tiff"
        onChange={handleFileChange}
        style={{ display: "none" }}
      />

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

          <div className="terrain-dropzone">

            <div className="dropzone-symbol">
              ↑
            </div>

            <strong>
              {file
                ? file.name
                : "NO TERRAIN DATASET SELECTED"}
            </strong>

            <span>
              {file
                ? `${(file.size / 1024 / 1024).toFixed(2)} MB`
                : "Select a GeoTIFF DEM to begin"}
            </span>

            <small>
              SOURCE REQUIREMENT · 5 m GEOREFERENCED DEM
            </small>

            <button
              type="button"
              className="setup-file-button"
              onClick={openFilePicker}
            >
              SELECT DATASET
            </button>

          </div>

          {error && (
            <div className="setup-error">
              {error}
            </div>
          )}

          <div className="setup-actions">

            <div className="selected-file">
              <span>
                SELECTED DATASET
              </span>

              <strong>
                {file
                  ? file.name
                  : "NO DATASET SELECTED"}
              </strong>
            </div>

            <button
              type="button"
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

            <div className="result-card">
              <span>
                DEM DIMENSIONS
              </span>

              <strong>
                {result.input?.width ?? "—"}
                {" × "}
                {result.input?.height ?? "—"}
              </strong>
            </div>

            <div className="result-card">
              <span>
                TILES ANALYZED
              </span>

              <strong>
                {result.processing?.tiles_analyzed ?? "—"}
              </strong>
            </div>

            <div className="result-card result-safe">
              <span>
                SAFE AREA
              </span>

              <strong>
                {result.global_hazard?.safe_percent != null
                  ? `${Number(
                      result.global_hazard.safe_percent
                    ).toFixed(2)}%`
                  : "—"}
              </strong>
            </div>

            <div className="result-card result-caution">
              <span>
                CAUTION AREA
              </span>

              <strong>
                {result.global_hazard?.caution_percent != null
                  ? `${Number(
                      result.global_hazard.caution_percent
                    ).toFixed(2)}%`
                  : "—"}
              </strong>
            </div>

            <div className="result-card result-hazard">
              <span>
                HAZARD AREA
              </span>

              <strong>
                {result.global_hazard?.hazard_percent != null
                  ? `${Number(
                      result.global_hazard.hazard_percent
                    ).toFixed(2)}%`
                  : "—"}
              </strong>
            </div>

            <div className="result-card result-decision">
              <span>
                LANDING DECISION
              </span>

              <strong>
                {result.landing_analysis?.decision ?? "—"}
              </strong>
            </div>

          </div>

          <div className="result-details">

            <div className="result-detail-card">

              <div className="setup-label">
                TERRAIN STATISTICS
              </div>

              <div className="detail-row">
                <span>
                  Elevation Minimum
                </span>

                <strong>
                  {result.terrain_statistics?.elevation_min != null
                    ? `${Number(
                        result.terrain_statistics.elevation_min
                      ).toFixed(2)} m`
                    : "—"}
                </strong>
              </div>

              <div className="detail-row">
                <span>
                  Elevation Maximum
                </span>

                <strong>
                  {result.terrain_statistics?.elevation_max != null
                    ? `${Number(
                        result.terrain_statistics.elevation_max
                      ).toFixed(2)} m`
                    : "—"}
                </strong>
              </div>

              <div className="detail-row">
                <span>
                  Source Resolution
                </span>

                <strong>
                  {result.processing?.source_gsd_m ?? "—"} m
                </strong>
              </div>

              <div className="detail-row">
                <span>
                  Output Resolution
                </span>

                <strong>
                  {result.processing?.output_gsd_m ?? "—"} m
                </strong>
              </div>

            </div>

            <div className="result-detail-card">

              <div className="setup-label">
                LANDING ZONE
              </div>

              <div className="landing-decision">
                <span>
                  SUITABILITY
                </span>

                <strong>
                  {result.landing_analysis?.suitability ?? "—"}
                </strong>
              </div>

              <div className="detail-row">
                <span>
                  Zone Size
                </span>

                <strong>
                  {result.landing_analysis?.landing_zone?.size_m != null
                    ? `${result.landing_analysis.landing_zone.size_m} m`
                    : "—"}
                </strong>
              </div>

              <div className="detail-row">
                <span>
                  Mean Hazard
                </span>

                <strong>
                  {result.landing_analysis?.landing_zone?.mean_hazard != null
                    ? Number(
                        result.landing_analysis.landing_zone.mean_hazard
                      ).toFixed(4)
                    : "—"}
                </strong>
              </div>

              <div className="detail-row">
                <span>
                  Maximum Hazard
                </span>

                <strong>
                  {result.landing_analysis?.landing_zone?.max_hazard != null
                    ? Number(
                        result.landing_analysis.landing_zone.max_hazard
                      ).toFixed(4)
                    : "—"}
                </strong>
              </div>

            </div>

          </div>

          {result.scientific_note && (
            <div className="scientific-note">

              <span className="setup-label">
                SCIENTIFIC NOTE
              </span>

              <p>
                {result.scientific_note}
              </p>

            </div>
          )}

        </div>
      )}

    </section>
  );
}