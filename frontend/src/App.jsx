import { useState } from "react";
import "./App.css";

const API_URL = "http://127.0.0.1:8000";

function App() {
  const [selectedFile, setSelectedFile] = useState(null);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function analyzeLandingSite() {
    if (!selectedFile) {
      setError("Please select a GeoTIFF DEM first.");
      return;
    }

    setLoading(true);
    setError("");
    setResult(null);

    try {
      const formData = new FormData();

      formData.append(
        "file",
        selectedFile
      );

      const response = await fetch(
        `${API_URL}/analyze`,
        {
          method: "POST",
          body: formData,
        }
      );

      if (!response.ok) {
        throw new Error(
          `Mission API returned ${response.status}`
        );
      }

      const data = await response.json();

      if (data.status !== "success") {
        throw new Error(
          data.message ||
          "Terrain analysis failed."
        );
      }

      setResult(data);
    } catch (err) {
      console.error(err);

      setError(
        err.message ||
        "Unable to connect to the Mission API."
      );
    } finally {
      setLoading(false);
    }
  }

  const landing =
    result?.landing_analysis?.landing_zone;

  const globalHazard =
    result?.global_hazard;

  const processing =
    result?.processing;

  const input =
    result?.input;

  const terrain =
    result?.terrain_statistics;

  return (
    <div className="app">

      {/* =================================================
          HEADER
      ================================================= */}

      <header className="header">

        <div className="brand">

          <div className="eyebrow">
            SIH • LUNAR LANDING SYSTEM
          </div>

          <h1>
            Lunar Landing Intelligence
          </h1>

          <p>
            AI-driven terrain reconstruction,
            hazard assessment and autonomous
            landing-site selection.
          </p>

        </div>

        <div className="system-status">

          <span className="status-dot"></span>

          SYSTEM ONLINE

        </div>

      </header>


      <main className="container">

        {/* =================================================
            MISSION CONTROL
        ================================================= */}

        <section className="mission-card">

          <div className="mission-info">

            <span className="section-label">
              MISSION ANALYSIS
            </span>

            <h2>
              Autonomous Landing-Site Assessment
            </h2>

            <p>
              Upload a 5 m GeoTIFF lunar DEM.
              The system analyzes the complete
              terrain, reconstructs a 1 m grid,
              evaluates hazards and selects
              the safest landing region.
            </p>

            <div className="upload-area">

              <label className="upload-label">
                SELECT LUNAR DEM
              </label>

              <input
                type="file"
                accept=".tif,.tiff"
                onChange={(event) => {

                  const file =
                    event.target.files?.[0] ||
                    null;

                  setSelectedFile(file);
                  setResult(null);
                  setError("");

                }}
              />

              {selectedFile && (

                <div className="selected-file">

                  SELECTED:

                  <strong>
                    {selectedFile.name}
                  </strong>

                </div>

              )}

            </div>

          </div>


          <button
            className="analyze-button"
            onClick={analyzeLandingSite}
            disabled={
              loading ||
              !selectedFile
            }
          >

            {loading
              ? "ANALYZING TERRAIN..."
              : "ANALYZE LANDING SITE"}

          </button>

        </section>


        {/* =================================================
            ERROR
        ================================================= */}

        {error && (

          <section className="error-card">

            <div className="error-title">
              ANALYSIS UNAVAILABLE
            </div>

            <div className="error-message">
              {error}
            </div>

            <div className="error-help">
              Make sure FastAPI is running on
              <strong>
                {" "}127.0.0.1:8000
              </strong>
              .
            </div>

          </section>

        )}


        {/* =================================================
            INITIAL STATE
        ================================================= */}

        {!result &&
          !loading &&
          !error && (

            <section className="empty-state">

              <div className="radar-circle">
                <div className="radar-dot"></div>
              </div>

              <h2>
                Mission analysis ready
              </h2>

              <p>
                Upload a lunar DEM and start
                the complete terrain-to-landing
                analysis pipeline.
              </p>

            </section>

        )}


        {/* =================================================
            LOADING
        ================================================= */}

        {loading && (

          <section className="empty-state">

            <div className="loader"></div>

            <h2>
              Processing lunar terrain
            </h2>

            <p>
              Analyzing every terrain tile,
              reconstructing the 1 m grid,
              calculating hazards and
              searching for a landing site.
            </p>

          </section>

        )}


        {/* =================================================
            RESULTS
        ================================================= */}

        {result && (

          <>

            {/* =============================================
                DECISION
            ============================================= */}

            <section className="decision-card">

              <div>

                <span className="section-label">
                  LANDING DECISION
                </span>

                <div className="decision-row">

                  <h2>
                    {result
                      .landing_analysis
                      .decision}
                  </h2>

                  <span className="safe-badge">

                    ✓{" "}

                    {
                      result
                        .landing_analysis
                        .suitability
                    }

                  </span>

                </div>

                <p>
                  The selected region has the
                  lowest evaluated terrain hazard
                  across the complete uploaded DEM.
                </p>

              </div>


              <div className="decision-score">

                <span>
                  MEAN HAZARD
                </span>

                <strong>

                  {landing.mean_hazard.toFixed(
                    4
                  )}

                </strong>

              </div>

            </section>


            {/* =============================================
                KEY METRICS
            ============================================= */}

            <section className="metrics-grid">

              <Metric
                label="SOURCE DEM"
                value={
                  input
                    ? `${input.width} × ${input.height}`
                    : "—"
                }
              />

              <Metric
                label="GLOBAL GRID"
                value={
                  processing
                    ? `${processing.global_grid[0]} × ${processing.global_grid[1]}`
                    : "—"
                }
              />

              <Metric
                label="MAX HAZARD"
                value={
                  globalHazard
                    ? globalHazard.maximum.toFixed(
                        4
                      )
                    : "—"
                }
              />

              <Metric
                label="TILES ANALYZED"
                value={
                  processing
                    ? processing.tiles_analyzed.toLocaleString()
                    : "—"
                }
              />

            </section>


            {/* =============================================
                GLOBAL TERRAIN
            ============================================= */}

            <section className="main-grid">

              <div className="panel large-panel">

                <div className="panel-header">

                  <div>

                    <span className="section-label">
                      GLOBAL TERRAIN
                    </span>

                    <h3>
                      Complete DEM Analysis
                    </h3>

                  </div>

                  <span className="live-label">
                    ANALYSIS COMPLETE
                  </span>

                </div>


                <div className="terrain-visual">

                  <div className="terrain-grid">

                    <div className="terrain-glow"></div>

                    <div className="terrain-center">

                      <div className="landing-marker">

                        <span>
                          LANDING
                        </span>

                      </div>

                    </div>

                  </div>

                  <div className="terrain-caption">

                    <span>
                      GLOBAL HAZARD FIELD
                    </span>

                    <strong>
                      1000 × 1000
                    </strong>

                  </div>

                </div>

              </div>


              {/* ===========================================
                  SURFACE DISTRIBUTION
              =========================================== */}

              <div className="panel">

                <div className="panel-header">

                  <div>

                    <span className="section-label">
                      TERRAIN INTELLIGENCE
                    </span>

                    <h3>
                      Surface Distribution
                    </h3>

                  </div>

                </div>


                <Distribution
                  label="SAFE"
                  value={
                    globalHazard.safe_percent
                  }
                  type="safe"
                />


                <Distribution
                  label="CAUTION"
                  value={
                    globalHazard.caution_percent
                  }
                  type="caution"
                />


                <Distribution
                  label="HAZARD"
                  value={
                    globalHazard.hazard_percent
                  }
                  type="hazard"
                />


                <div className="divider"></div>


                <InfoRow
                  label="Source resolution"
                  value={
                    `${processing.source_gsd_m} m`
                  }
                />


                <InfoRow
                  label="Output resolution"
                  value={
                    `${processing.output_gsd_m} m`
                  }
                />


                <InfoRow
                  label="Tiles analyzed"
                  value={
                    processing.tiles_analyzed.toLocaleString()
                  }
                />


                <InfoRow
                  label="Hazard pixels"
                  value={
                    globalHazard.hazard_pixels.toLocaleString()
                  }
                />

              </div>

            </section>


            {/* =============================================
                LANDING SITE
            ============================================= */}

            <section className="section-block">

              <div className="section-heading">

                <div>

                  <span className="section-label">
                    LANDING TARGET
                  </span>

                  <h2>
                    Selected Landing Region
                  </h2>

                </div>

              </div>


              <div className="landing-target-grid">

                <InfoRow
                  label="Decision"
                  value={
                    result
                      .landing_analysis
                      .decision
                  }
                />


                <InfoRow
                  label="Suitability"
                  value={
                    result
                      .landing_analysis
                      .suitability
                  }
                />


                <InfoRow
                  label="Landing size"
                  value={
                    `${landing.size_m} m`
                  }
                />


                <InfoRow
                  label="Grid row"
                  value={
                    landing.row_1m_grid
                  }
                />


                <InfoRow
                  label="Grid column"
                  value={
                    landing.col_1m_grid
                  }
                />


                <InfoRow
                  label="Mean hazard"
                  value={
                    landing.mean_hazard.toFixed(
                      4
                    )
                  }
                />


                <InfoRow
                  label="Maximum hazard"
                  value={
                    landing.max_hazard.toFixed(
                      4
                    )
                  }
                />

              </div>

            </section>


            {/* =============================================
                HAZARD MAPS
            ============================================= */}

            <section className="section-block">

              <div className="section-heading">

                <div>

                  <span className="section-label">
                    TERRAIN ANALYSIS
                  </span>

                  <h2>
                    Hazard Intelligence Maps
                  </h2>

                </div>

              </div>


              <div className="maps-grid">

                <MapCard
                  title="SLOPE"
                  description="Terrain gradient"
                  src="/outputs/hazard/slope_map.png"
                />


                <MapCard
                  title="ROUGHNESS"
                  description="Surface irregularity"
                  src="/outputs/hazard/roughness_map.png"
                />


                <MapCard
                  title="HAZARD SCORE"
                  description="Combined terrain risk"
                  src="/outputs/hazard/hazard_score.png"
                />


                <MapCard
                  title="LANDING SUITABILITY"
                  description="Final landing classification"
                  src="/outputs/hazard/landing_suitability.png"
                />

              </div>

            </section>


            {/* =============================================
                TERRAIN STATISTICS
            ============================================= */}

            <section className="section-block">

              <div className="section-heading">

                <div>

                  <span className="section-label">
                    ELEVATION INTELLIGENCE
                  </span>

                  <h2>
                    Terrain Statistics
                  </h2>

                </div>

              </div>


              <div className="metrics-grid">

                <Metric
                  label="MIN ELEVATION"
                  value={
                    `${terrain.elevation_min.toFixed(2)} m`
                  }
                />

                <Metric
                  label="MAX ELEVATION"
                  value={
                    `${terrain.elevation_max.toFixed(2)} m`
                  }
                />

                <Metric
                  label="SAFE AREA"
                  value={
                    `${globalHazard.safe_percent.toFixed(2)}%`
                  }
                />

                <Metric
                  label="HAZARD AREA"
                  value={
                    `${globalHazard.hazard_percent.toFixed(2)}%`
                  }
                />

              </div>

            </section>


            {/* =============================================
                MISSION SUMMARY
            ============================================= */}

            <section className="coordinate-card">

              <div>

                <span className="section-label">
                  MISSION SUMMARY
                </span>

                <h2>
                  Autonomous Landing Assessment
                </h2>

                <p>
                  The complete uploaded DEM was
                  processed using tiled terrain
                  analysis and weighted hazard
                  fusion. The system selected the
                  lowest-risk landing region.
                </p>

              </div>


              <div className="coordinate-values">

                <div>

                  <span>
                    LANDING ROW
                  </span>

                  <strong>
                    {landing.row_1m_grid}
                  </strong>

                </div>


                <div>

                  <span>
                    LANDING COLUMN
                  </span>

                  <strong>
                    {landing.col_1m_grid}
                  </strong>

                </div>

              </div>

            </section>


            {/* =============================================
                SCIENTIFIC NOTE
            ============================================= */}

            <section className="scientific-note">

              <span>
                SCIENTIFIC NOTE
              </span>

              <p>
                {
                  result.scientific_note
                }
              </p>

            </section>

          </>

        )}

      </main>


      <footer>

        LUNAR LANDING INTELLIGENCE

        <span>
          •
        </span>

        AI TERRAIN ANALYSIS PLATFORM

      </footer>

    </div>
  );
}


/* =========================================================
   COMPONENTS
   ========================================================= */


function Metric({
  label,
  value,
}) {
  return (

    <div className="metric-card">

      <span>
        {label}
      </span>

      <strong>
        {value}
      </strong>

    </div>

  );
}


function Distribution({
  label,
  value,
  type,
}) {
  return (

    <div className="distribution">

      <div className="distribution-header">

        <span>
          {label}
        </span>

        <strong>
          {value.toFixed(2)}%
        </strong>

      </div>


      <div className="bar">

        <div
          className={`bar-fill ${type}`}
          style={{
            width: `${Math.max(
              value,
              0.5
            )}%`,
          }}
        ></div>

      </div>

    </div>

  );
}


function InfoRow({
  label,
  value,
}) {
  return (

    <div className="info-row">

      <span>
        {label}
      </span>

      <strong>
        {value}
      </strong>

    </div>

  );
}


function MapCard({
  title,
  description,
  src,
}) {
  return (

    <div className="map-card">

      <div className="map-card-header">

        <div>

          <strong>
            {title}
          </strong>

          <span>
            {description}
          </span>

        </div>

      </div>


      <div className="map-image">

        <img
          src={src}
          alt={title}
        />

      </div>

    </div>

  );
}


export default App;