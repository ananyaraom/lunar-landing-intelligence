import { useRef, useState } from "react";
import { analyzeTerrain } from "../services/api";
import "./MissionReport.css";

function ReportMetric({ label, value, unit = "" }) {
  return (
    <div className="report-metric">
      <span>{label}</span>

      <strong>
        {value}
        {unit && <small>{unit}</small>}
      </strong>
    </div>
  );
}

function MissionReport() {
  const fileInputRef = useRef(null);

  const [file, setFile] = useState(null);
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  function handleFileChange(event) {
    const selected = event.target.files?.[0];

    setError("");
    setReport(null);

    if (!selected) {
      setFile(null);
      return;
    }

    const extension = selected.name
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

    setFile(selected);
  }

  async function generateReport() {
    if (!file) {
      setError("Please select a GeoTIFF DEM first.");
      return;
    }

    setLoading(true);
    setError("");

    try {
      const data = await analyzeTerrain(file);
      setReport(data);
    } catch (err) {
      setError(
        err?.message ||
          "Unable to generate mission report."
      );
    } finally {
      setLoading(false);
    }
  }

  function downloadReport() {
    if (!report) return;

    const input = report.input || {};
    const processing = report.processing || {};
    const hazard = report.global_hazard || {};
    const landing = report.landing_analysis || {};
    const zone = landing.landing_zone || {};
    const terrain = report.terrain_statistics || {};

    const text = `
LUNAR LANDING INTELLIGENCE
MISSION ASSESSMENT REPORT
============================================================

MISSION STATUS
------------------------------------------------------------
Status: ${report.status || "N/A"}
System: ${report.system?.name || "N/A"}
Version: ${report.system?.version || "N/A"}

INPUT DATA
------------------------------------------------------------
Filename: ${input.filename || "N/A"}
Format: ${input.format || "N/A"}
Dimensions: ${input.width || "N/A"} x ${
      input.height || "N/A"
    }
CRS: ${input.crs || "N/A"}
Source Pixel Size: ${
      input.pixel_size_x_m ?? "N/A"
    } m

PROCESSING
------------------------------------------------------------
Tiles Generated: ${
      processing.tiles_generated ?? "N/A"
    }
Tiles Analyzed: ${
      processing.tiles_analyzed ?? "N/A"
    }
Source GSD: ${
      processing.source_gsd_m ?? "N/A"
    } m
Output GSD: ${
      processing.output_gsd_m ?? "N/A"
    } m
Global Grid: ${
      processing.global_grid
        ? processing.global_grid.join(" x ")
        : "N/A"
    }

GLOBAL HAZARD
------------------------------------------------------------
Mean Hazard: ${
      hazard.mean !== undefined
        ? Number(hazard.mean).toFixed(4)
        : "N/A"
    }

Maximum Hazard: ${
      hazard.maximum !== undefined
        ? Number(hazard.maximum).toFixed(4)
        : "N/A"
    }

Safe Pixels: ${
      hazard.safe_pixels ?? "N/A"
    }

Safe Percentage: ${
      hazard.safe_percent !== undefined
        ? Number(hazard.safe_percent).toFixed(2)
        : "N/A"
    }%

Caution Pixels: ${
      hazard.caution_pixels ?? "N/A"
    }

Caution Percentage: ${
      hazard.caution_percent !== undefined
        ? Number(hazard.caution_percent).toFixed(2)
        : "N/A"
    }%

Hazard Pixels: ${
      hazard.hazard_pixels ?? "N/A"
    }

Hazard Percentage: ${
      hazard.hazard_percent !== undefined
        ? Number(hazard.hazard_percent).toFixed(2)
        : "N/A"
    }%

LANDING ASSESSMENT
------------------------------------------------------------
Decision: ${
      landing.decision || "N/A"
    }

Suitability: ${
      landing.suitability || "N/A"
    }

Landing Zone Size: ${
      zone.size_m ?? "N/A"
    } m

Mean Hazard: ${
      zone.mean_hazard !== undefined
        ? Number(zone.mean_hazard).toFixed(4)
        : "N/A"
    }

Maximum Hazard: ${
      zone.max_hazard !== undefined
        ? Number(zone.max_hazard).toFixed(4)
        : "N/A"
    }

Center Row: ${
      zone.center_row_1m_grid !== undefined
        ? Number(zone.center_row_1m_grid).toFixed(2)
        : "N/A"
    }

Center Column: ${
      zone.center_col_1m_grid !== undefined
        ? Number(zone.center_col_1m_grid).toFixed(2)
        : "N/A"
    }

Source Row: ${
      zone.source_row !== undefined
        ? Number(zone.source_row).toFixed(2)
        : "N/A"
    }

Source Column: ${
      zone.source_col !== undefined
        ? Number(zone.source_col).toFixed(2)
        : "N/A"
    }

Reason:
${landing.reason || "N/A"}

TERRAIN STATISTICS
------------------------------------------------------------
Minimum Elevation: ${
      terrain.elevation_min !== undefined
        ? Number(terrain.elevation_min).toFixed(4)
        : "N/A"
    }

Maximum Elevation: ${
      terrain.elevation_max !== undefined
        ? Number(terrain.elevation_max).toFixed(4)
        : "N/A"
    }

Mean Elevation: ${
      terrain.elevation_mean !== undefined
        ? Number(terrain.elevation_mean).toFixed(4)
        : "N/A"
    }

============================================================
END OF MISSION REPORT
============================================================
`;

    const blob = new Blob([text], {
      type: "text/plain",
    });

    const url = URL.createObjectURL(blob);

    const link = document.createElement("a");

    link.href = url;
    link.download = "lunar_mission_report.txt";

    document.body.appendChild(link);

    link.click();

    link.remove();

    URL.revokeObjectURL(url);
  }

  const input = report?.input;
  const processing = report?.processing;
  const hazard = report?.global_hazard;
  const landing = report?.landing_analysis;
  const zone = landing?.landing_zone;
  const terrain = report?.terrain_statistics;

  return (
    <section className="mission-report-page">

      {/* HEADER */}

      <div className="report-header">

        <div>

          <div className="report-eyebrow">
            MISSION OUTPUT
          </div>

          <h1>Mission Report</h1>

          <p>
            Generate a complete assessment of the
            analyzed lunar terrain and selected
            landing region.
          </p>

        </div>

        <div className="report-status">
          <span />

          {report
            ? "REPORT READY"
            : "REPORT ENGINE READY"}
        </div>

      </div>


      {/* FILE INPUT */}

      <input
        ref={fileInputRef}
        type="file"
        accept=".tif,.tiff,image/tiff"
        onChange={handleFileChange}
        style={{ display: "none" }}
      />


      {/* INITIAL STATE */}

      {!report && (

        <div className="report-input-card">

          <div>

            <span className="report-section-label">
              REPORT SOURCE
            </span>

            <h2>
              Select a lunar terrain dataset
            </h2>

            <p>
              Upload the same 5 m GeoTIFF DEM
              used by the terrain analysis pipeline.
            </p>


            {file && (

              <div className="report-file">

                <div className="report-file-icon">
                  DEM
                </div>

                <div>

                  <strong>
                    {file.name}
                  </strong>

                  <small>
                    Ready for report generation
                  </small>

                </div>

              </div>

            )}


            {error && (

              <div className="report-error">
                {error}
              </div>

            )}

          </div>


          <div className="report-actions">

            <button
              type="button"
              className="report-secondary-button"
              onClick={() =>
                fileInputRef.current?.click()
              }
            >
              SELECT DEM
            </button>


            <button
              type="button"
              className="report-primary-button"
              disabled={!file || loading}
              onClick={generateReport}
            >
              {loading
                ? "GENERATING..."
                : "GENERATE REPORT"}
            </button>

          </div>

        </div>

      )}


      {/* GENERATED REPORT */}

      {report && (

        <>

          {/* FINAL DECISION */}

          <div className="report-decision">

            <div>

              <span>
                FINAL LANDING DECISION
              </span>

              <strong>
                {landing?.decision || "N/A"}
              </strong>

              <small>
                Suitability:{" "}
                {landing?.suitability || "N/A"}
              </small>

            </div>


            <button
              type="button"
              className="report-download-button"
              onClick={downloadReport}
            >
              DOWNLOAD REPORT
            </button>

          </div>


          {/* TOP METRICS */}

          <div className="report-metrics">

            <ReportMetric
              label="SAFE TERRAIN"
              value={
                hazard?.safe_percent !== undefined
                  ? Number(
                      hazard.safe_percent
                    ).toFixed(2)
                  : "—"
              }
              unit="%"
            />


            <ReportMetric
              label="CAUTION TERRAIN"
              value={
                hazard?.caution_percent !== undefined
                  ? Number(
                      hazard.caution_percent
                    ).toFixed(2)
                  : "—"
              }
              unit="%"
            />


            <ReportMetric
              label="HAZARD TERRAIN"
              value={
                hazard?.hazard_percent !== undefined
                  ? Number(
                      hazard.hazard_percent
                    ).toFixed(2)
                  : "—"
              }
              unit="%"
            />


            <ReportMetric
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


          {/* INPUT + PROCESSING */}

          <div className="report-grid">

            <div className="report-panel">

              <span>DATASET</span>

              <h2>
                Input Information
              </h2>


              <div className="report-list">

                <div>
                  <span>FILE</span>

                  <strong>
                    {input?.filename || "N/A"}
                  </strong>
                </div>


                <div>
                  <span>FORMAT</span>

                  <strong>
                    {input?.format || "N/A"}
                  </strong>
                </div>


                <div>
                  <span>DIMENSIONS</span>

                  <strong>
                    {input?.width || "N/A"} ×{" "}
                    {input?.height || "N/A"}
                  </strong>
                </div>


                <div>
                  <span>PIXEL SIZE</span>

                  <strong>
                    {input?.pixel_size_x_m ??
                      "N/A"}{" "}
                    m
                  </strong>
                </div>


                <div>
                  <span>CRS</span>

                  <strong>
                    {input?.crs || "N/A"}
                  </strong>
                </div>

              </div>

            </div>


            <div className="report-panel">

              <span>PROCESSING</span>

              <h2>
                Pipeline Statistics
              </h2>


              <div className="report-list">

                <div>
                  <span>
                    TILES GENERATED
                  </span>

                  <strong>
                    {processing?.tiles_generated ??
                      "N/A"}
                  </strong>
                </div>


                <div>
                  <span>
                    TILES ANALYZED
                  </span>

                  <strong>
                    {processing?.tiles_analyzed ??
                      "N/A"}
                  </strong>
                </div>


                <div>
                  <span>SOURCE GSD</span>

                  <strong>
                    {processing?.source_gsd_m ??
                      "N/A"}{" "}
                    m
                  </strong>
                </div>


                <div>
                  <span>OUTPUT GSD</span>

                  <strong>
                    {processing?.output_gsd_m ??
                      "N/A"}{" "}
                    m
                  </strong>
                </div>


                <div>
                  <span>GLOBAL GRID</span>

                  <strong>
                    {processing?.global_grid
                      ? processing.global_grid.join(
                          " × "
                        )
                      : "N/A"}
                  </strong>
                </div>

              </div>

            </div>

          </div>


          {/* LANDING + COORDINATES */}

          <div className="report-grid">

            <div className="report-panel">

              <span>LANDING ZONE</span>

              <h2>
                Recommended Region
              </h2>


              <div className="report-list">

                <div>
                  <span>DECISION</span>

                  <strong className="green">
                    {landing?.decision ||
                      "N/A"}
                  </strong>
                </div>


                <div>
                  <span>SUITABILITY</span>

                  <strong>
                    {landing?.suitability ||
                      "N/A"}
                  </strong>
                </div>


                <div>
                  <span>ZONE SIZE</span>

                  <strong>
                    {zone?.size_m ??
                      "N/A"}{" "}
                    m
                  </strong>
                </div>


                <div>
                  <span>MEAN HAZARD</span>

                  <strong>
                    {zone?.mean_hazard !== undefined
                      ? Number(
                          zone.mean_hazard
                        ).toFixed(4)
                      : "N/A"}
                  </strong>
                </div>


                <div>
                  <span>MAX HAZARD</span>

                  <strong>
                    {zone?.max_hazard !== undefined
                      ? Number(
                          zone.max_hazard
                        ).toFixed(4)
                      : "N/A"}
                  </strong>
                </div>

              </div>

            </div>


            <div className="report-panel">

              <span>LOCATION</span>

              <h2>
                Landing Grid Coordinates
              </h2>


              <div className="coordinate-box">

                <div>
                  <span>CENTER ROW</span>

                  <strong>
                    {zone?.center_row_1m_grid !==
                    undefined
                      ? Number(
                          zone.center_row_1m_grid
                        ).toFixed(2)
                      : "N/A"}
                  </strong>
                </div>


                <div>
                  <span>CENTER COLUMN</span>

                  <strong>
                    {zone?.center_col_1m_grid !==
                    undefined
                      ? Number(
                          zone.center_col_1m_grid
                        ).toFixed(2)
                      : "N/A"}
                  </strong>
                </div>


                <div>
                  <span>SOURCE ROW</span>

                  <strong>
                    {zone?.source_row !==
                    undefined
                      ? Number(
                          zone.source_row
                        ).toFixed(2)
                      : "N/A"}
                  </strong>
                </div>


                <div>
                  <span>SOURCE COLUMN</span>

                  <strong>
                    {zone?.source_col !==
                    undefined
                      ? Number(
                          zone.source_col
                        ).toFixed(2)
                      : "N/A"}
                  </strong>
                </div>

              </div>

            </div>

          </div>


          {/* TERRAIN STATISTICS */}

          <div className="report-panel report-terrain">

            <span>TERRAIN STATISTICS</span>

            <h2>
              Surface Assessment
            </h2>


            <div className="terrain-stat-grid">

              <div>
                <span>
                  MIN ELEVATION
                </span>

                <strong>
                  {terrain?.elevation_min !==
                  undefined
                    ? Number(
                        terrain.elevation_min
                      ).toFixed(3)
                    : "N/A"}
                </strong>
              </div>


              <div>
                <span>
                  MAX ELEVATION
                </span>

                <strong>
                  {terrain?.elevation_max !==
                  undefined
                    ? Number(
                        terrain.elevation_max
                      ).toFixed(3)
                    : "N/A"}
                </strong>
              </div>


              <div>
                <span>
                  MEAN ELEVATION
                </span>

                <strong>
                  {terrain?.elevation_mean !==
                  undefined
                    ? Number(
                        terrain.elevation_mean
                      ).toFixed(3)
                    : "N/A"}
                </strong>
              </div>


              <div>
                <span>
                  MAX GLOBAL HAZARD
                </span>

                <strong>
                  {hazard?.maximum !== undefined
                    ? Number(
                        hazard.maximum
                      ).toFixed(3)
                    : "N/A"}
                </strong>
              </div>

            </div>


            <div className="report-reason">

              <span>
                MISSION REASONING
              </span>

              <p>
                {landing?.reason ||
                  "No mission reasoning was returned by the analysis engine."}
              </p>

            </div>

          </div>


          {/* RESET */}

          <div className="report-footer-actions">

            <button
              type="button"
              className="report-secondary-button"
              onClick={() => {
                setFile(null);
                setReport(null);
                setError("");
              }}
            >
              GENERATE ANOTHER REPORT
            </button>

          </div>

        </>

      )}

    </section>
  );
}

export default MissionReport;