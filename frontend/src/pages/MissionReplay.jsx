import { useRef, useState } from "react";
import { analyzeTerrain } from "../services/api";
import "./MissionReplay.css";

const stages = [
  {
    number: "01",
    title: "DEM Validation",
    description:
      "Validate the uploaded GeoTIFF and verify source resolution.",
  },
  {
    number: "02",
    title: "Terrain Tiling",
    description:
      "Divide the complete DEM into analysis tiles.",
  },
  {
    number: "03",
    title: "Terrain Analysis",
    description:
      "Evaluate terrain characteristics across every tile.",
  },
  {
    number: "04",
    title: "Global Hazard Analysis",
    description:
      "Assemble tile results into the complete global hazard grid.",
  },
  {
    number: "05",
    title: "Landing-Zone Selection",
    description:
      "Evaluate candidate regions and select the lowest-hazard region.",
  },
  {
    number: "06",
    title: "Mission Decision",
    description:
      "Generate the final landing recommendation.",
  },
];

function MissionReplay() {
  const fileInputRef = useRef(null);

  const [file, setFile] = useState(null);
  const [result, setResult] = useState(null);
  const [running, setRunning] = useState(false);
  const [activeStage, setActiveStage] = useState(0);
  const [error, setError] = useState("");

  function handleFileChange(event) {
    const selectedFile = event.target.files?.[0];

    setError("");
    setResult(null);
    setActiveStage(0);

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

  async function startReplay() {
    if (!file) {
      setError("Please select a GeoTIFF DEM first.");
      return;
    }

    setRunning(true);
    setResult(null);
    setError("");
    setActiveStage(0);

    try {
      /*
       * The backend performs the complete mission pipeline
       * during this request. The UI advances through the
       * corresponding mission stages while the request runs.
       */

      setActiveStage(1);

      const data = await analyzeTerrain(file);

      setActiveStage(2);

      await new Promise((resolve) =>
        setTimeout(resolve, 350)
      );

      setActiveStage(3);

      await new Promise((resolve) =>
        setTimeout(resolve, 350)
      );

      setActiveStage(4);

      await new Promise((resolve) =>
        setTimeout(resolve, 350)
      );

      setActiveStage(5);

      await new Promise((resolve) =>
        setTimeout(resolve, 350)
      );

      setActiveStage(6);

      setResult(data);
    } catch (err) {
      setError(
        err?.message ||
          "Mission replay failed."
      );
    } finally {
      setRunning(false);
    }
  }

  const input = result?.input;
  const processing = result?.processing;
  const hazard = result?.global_hazard;
  const landing = result?.landing_analysis;
  const zone = landing?.landing_zone;

  return (
    <section className="mission-replay-page">
      <div className="replay-header">
        <div>
          <div className="replay-eyebrow">
            MISSION TIMELINE
          </div>

          <h1>Mission Replay</h1>

          <p>
            Replay the complete lunar terrain
            intelligence pipeline from DEM
            validation through final landing
            recommendation.
          </p>
        </div>

        <div className="replay-status">
          <span />
          {running
            ? "MISSION PROCESSING"
            : result
            ? "MISSION COMPLETE"
            : "REPLAY READY"}
        </div>
      </div>

      <input
        ref={fileInputRef}
        type="file"
        accept=".tif,.tiff,image/tiff"
        onChange={handleFileChange}
        style={{ display: "none" }}
      />

      <div className="replay-control-card">
        <div>
          <div className="replay-label">
            MISSION DATASET
          </div>

          <h2>
            {file
              ? file.name
              : "No terrain dataset selected"}
          </h2>

          <p>
            Load the same 5 m GeoTIFF DEM used
            for mission analysis.
          </p>
        </div>

        <div className="replay-controls">
          <button
            type="button"
            className="replay-secondary-button"
            onClick={() =>
              fileInputRef.current?.click()
            }
            disabled={running}
          >
            SELECT DEM
          </button>

          <button
            type="button"
            className="replay-primary-button"
            onClick={startReplay}
            disabled={!file || running}
          >
            {running
              ? "REPLAYING..."
              : "START MISSION REPLAY"}
          </button>
        </div>
      </div>

      {error && (
        <div className="replay-error">
          {error}
        </div>
      )}

      <div className="replay-layout">
        <div className="replay-timeline-card">
          <div className="replay-card-header">
            <div>
              <span>MISSION SEQUENCE</span>
              <h2>Analysis Pipeline</h2>
            </div>

            <div className="replay-progress">
              {activeStage}/6
            </div>
          </div>

          <div className="replay-timeline">
            {stages.map((stage, index) => {
              const stageNumber = index + 1;

              const completed =
                activeStage >= stageNumber;

              const active =
                activeStage === stageNumber;

              return (
                <div
                  key={stage.number}
                  className={`replay-stage ${
                    completed
                      ? "completed"
                      : ""
                  } ${
                    active
                      ? "active"
                      : ""
                  }`}
                >
                  <div className="replay-stage-marker">
                    {completed
                      ? "✓"
                      : stage.number}
                  </div>

                  <div className="replay-stage-content">
                    <div className="replay-stage-top">
                      <strong>
                        {stage.title}
                      </strong>

                      <span>
                        {completed
                          ? "COMPLETE"
                          : active
                          ? "PROCESSING"
                          : "PENDING"}
                      </span>
                    </div>

                    <p>
                      {stage.description}
                    </p>

                    {stageNumber === 1 &&
                      result && (
                        <div className="stage-data">
                          <span>
                            FORMAT
                          </span>
                          <strong>
                            {input?.format ||
                              "GeoTIFF DEM"}
                          </strong>

                          <span>
                            RESOLUTION
                          </span>
                          <strong>
                            {input?.pixel_size_x_m ??
                              "—"}{" "}
                            m
                          </strong>
                        </div>
                      )}

                    {stageNumber === 2 &&
                      result && (
                        <div className="stage-data">
                          <span>
                            TILES
                          </span>
                          <strong>
                            {processing?.tiles_generated ??
                              "—"}
                          </strong>

                          <span>
                            OUTPUT GRID
                          </span>
                          <strong>
                            {processing?.global_grid?.[0] ??
                              "—"}{" "}
                            ×{" "}
                            {processing?.global_grid?.[1] ??
                              "—"}
                          </strong>
                        </div>
                      )}

                    {stageNumber === 4 &&
                      result && (
                        <div className="stage-data">
                          <span>
                            SAFE
                          </span>
                          <strong className="safe-text">
                            {hazard?.safe_percent !==
                            undefined
                              ? Number(
                                  hazard.safe_percent
                                ).toFixed(2)
                              : "—"}
                            %
                          </strong>

                          <span>
                            HAZARD
                          </span>
                          <strong className="hazard-text">
                            {hazard?.hazard_percent !==
                            undefined
                              ? Number(
                                  hazard.hazard_percent
                                ).toFixed(2)
                              : "—"}
                            %
                          </strong>
                        </div>
                      )}

                    {stageNumber === 5 &&
                      result && (
                        <div className="stage-data">
                          <span>
                            ZONE
                          </span>
                          <strong>
                            {zone?.size_m ??
                              "—"}{" "}
                            m
                          </strong>

                          <span>
                            MEAN HAZARD
                          </span>
                          <strong>
                            {zone?.mean_hazard !==
                            undefined
                              ? Number(
                                  zone.mean_hazard
                                ).toFixed(3)
                              : "—"}
                          </strong>
                        </div>
                      )}

                    {stageNumber === 6 &&
                      result && (
                        <div className="stage-decision">
                          <span>
                            FINAL DECISION
                          </span>

                          <strong>
                            {landing?.decision ||
                              "—"}
                          </strong>
                        </div>
                      )}
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        <div className="replay-summary-card">
          <div className="replay-card-header">
            <div>
              <span>MISSION RESULT</span>
              <h2>Replay Summary</h2>
            </div>
          </div>

          {!result && (
            <div className="replay-empty">
              <div className="replay-empty-icon">
                ▶
              </div>

              <strong>
                Awaiting mission replay
              </strong>

              <p>
                Select a terrain dataset and
                start the replay to populate
                mission results.
              </p>
            </div>
          )}

          {result && (
            <>
              <div
                className={`replay-result ${
                  landing?.suitability ===
                  "SAFE"
                    ? "safe"
                    : landing?.suitability ===
                      "CAUTION"
                    ? "caution"
                    : "danger"
                }`}
              >
                <span>
                  LANDING DECISION
                </span>

                <strong>
                  {landing?.decision ||
                    "—"}
                </strong>

                <small>
                  {landing?.suitability ||
                    "UNKNOWN"}
                </small>
              </div>

              <div className="replay-result-list">
                <div>
                  <span>
                    DATASET
                  </span>

                  <strong>
                    {input?.filename ||
                      "—"}
                  </strong>
                </div>

                <div>
                  <span>
                    DEM DIMENSIONS
                  </span>

                  <strong>
                    {input?.width ??
                      "—"}{" "}
                    ×{" "}
                    {input?.height ??
                      "—"}
                  </strong>
                </div>

                <div>
                  <span>
                    TILES ANALYZED
                  </span>

                  <strong>
                    {processing?.tiles_analyzed ??
                      "—"}
                  </strong>
                </div>

                <div>
                  <span>
                    SAFE AREA
                  </span>

                  <strong className="safe-text">
                    {hazard?.safe_percent !==
                    undefined
                      ? Number(
                          hazard.safe_percent
                        ).toFixed(2)
                      : "—"}
                    %
                  </strong>
                </div>

                <div>
                  <span>
                    MEAN HAZARD
                  </span>

                  <strong>
                    {hazard?.mean !==
                    undefined
                      ? Number(
                          hazard.mean
                        ).toFixed(3)
                      : "—"}
                  </strong>
                </div>
              </div>
            </>
          )}
        </div>
      </div>

      {result && (
        <div className="replay-complete-banner">
          <div>
            <span>
              MISSION REPLAY COMPLETE
            </span>

            <strong>
              Complete terrain intelligence
              pipeline executed successfully.
            </strong>
          </div>

          <button
            type="button"
            className="replay-secondary-button"
            onClick={() => {
              setResult(null);
              setFile(null);
              setActiveStage(0);
              setError("");
            }}
          >
            NEW REPLAY
          </button>
        </div>
      )}
    </section>
  );
}

export default MissionReplay;