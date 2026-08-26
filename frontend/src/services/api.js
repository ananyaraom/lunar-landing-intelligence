const API_BASE_URL =
  "https://lunar-landing-intelligence.onrender.com";

/**
 * Check whether the Lunar Landing Intelligence
 * backend is available.
 */
export async function checkBackendHealth() {
  const response = await fetch(
    `${API_BASE_URL}/health`
  );

  if (!response.ok) {
    throw new Error(
      `Backend health check failed: ${response.status}`
    );
  }

  return response.json();
}

/**
 * Upload a lunar GeoTIFF DEM and run the
 * complete terrain + hazard pipeline.
 */
export async function analyzeTerrain(file) {
  if (!file) {
    throw new Error("No terrain file selected.");
  }

  const extension = file.name
    .split(".")
    .pop()
    ?.toLowerCase();

  if (
    extension !== "tif" &&
    extension !== "tiff"
  ) {
    throw new Error(
      "Please select a GeoTIFF DEM (.tif or .tiff)."
    );
  }

  const formData = new FormData();

  formData.append("file", file);

  try {
    const response = await fetch(
      `${API_BASE_URL}/analyze`,
      {
        method: "POST",
        body: formData,
      }
    );

    let data;

    try {
      data = await response.json();
    } catch {
      throw new Error(
        "Backend returned an invalid response."
      );
    }

    if (!response.ok) {
      throw new Error(
        data?.detail ||
          `Terrain analysis failed: ${response.status}`
      );
    }

    return data;
  } catch (error) {
    if (
      error instanceof Error &&
      error.message !== "Failed to fetch"
    ) {
      throw error;
    }

    throw new Error(
      "Unable to connect to the terrain analysis backend. Make sure the deployed FastAPI server is running."
    );
  }
}