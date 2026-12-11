
import React, { useState, useEffect } from "react";
import "./App.css";

import {
  uploadXray,
  analyzeXray,
  getAnalysis,
  getAllAnalyses,
} from "./services/api";

// Convert API errors into readable text.
const getErrorMessage = (err, fallback) => {
  const detail = err.response?.data?.detail;

  if (Array.isArray(detail)) {
    return detail
      .map((item) => {
        if (typeof item === "string") return item;
        return item.msg || JSON.stringify(item);
      })
      .join(", ");
  }

  if (typeof detail === "string") {
    return detail;
  }

  if (detail && typeof detail === "object") {
    return detail.msg || JSON.stringify(detail);
  }

  return err.message || fallback;
};

function App() {
  const [selectedFile, setSelectedFile] = useState(null);
  const [preview, setPreview] = useState(null);

  const [uploadId, setUploadId] = useState(null);
  const [description, setDescription] = useState("");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  // History retrieved from MongoDB
  const [history, setHistory] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(true);

  // ----------------------------------
  // 1. Fetch history from MongoDB
  // ----------------------------------

  const fetchHistory = async () => {
    try {
      setHistoryLoading(true);

      const response = await getAllAnalyses();

      setHistory(response.analyses || []);
    } catch (err) {
      console.error("History loading error:", err);

      setError(
        getErrorMessage(
          err,
          "Unable to load analysis history."
        )
      );
    } finally {
      setHistoryLoading(false);
    }
  };

  // Automatically load history when dashboard opens
  useEffect(() => {
    fetchHistory();
  }, []);

  // ----------------------------------
  // 2. Select and validate X-ray image
  // ----------------------------------

  const handleFileChange = (event) => {
    const file = event.target.files[0];

    if (!file) return;

    setError("");

    if (!["image/jpeg", "image/png"].includes(file.type)) {
      setError("Only JPEG and PNG images are supported.");
      event.target.value = "";
      return;
    }

    if (file.size > 10 * 1024 * 1024) {
      setError("Image size must not exceed 10 MB.");
      event.target.value = "";
      return;
    }

    // Release previous preview URL
    if (preview) {
      URL.revokeObjectURL(preview);
    }

    setSelectedFile(file);
    setPreview(URL.createObjectURL(file));

    setUploadId(null);
    setDescription("");
  };

  // ----------------------------------
  // 3. Upload and analyze X-ray image
  // ----------------------------------

  const handleAnalyze = async () => {
    if (!selectedFile) {
      setError("Please select an X-ray image first.");
      return;
    }

    try {
      setLoading(true);
      setError("");
      setDescription("");

      // STEP 1: Upload image to FastAPI
      const uploadResponse = await uploadXray(selectedFile);

      const id = uploadResponse.upload_id;

      if (!id) {
        throw new Error(
          "Upload succeeded but no upload ID was returned."
        );
      }

      setUploadId(id);

      // STEP 2: Generate AI description using Groq
      const analysisResponse = await analyzeXray(id);

      if (!analysisResponse.description) {
        throw new Error(
          "The AI model did not return a description."
        );
      }

      setDescription(analysisResponse.description);

      // STEP 3: Refresh history from MongoDB
      await fetchHistory();

    } catch (err) {
      console.error(
        "Analysis error:",
        err.response?.data || err
      );

      setError(
        getErrorMessage(
          err,
          "Something went wrong during image analysis."
        )
      );
    } finally {
      setLoading(false);
    }
  };

  // ----------------------------------
  // 4. Retrieve previously saved analysis
  // ----------------------------------

  const handleRetrieveAnalysis = async (id) => {
    try {
      setLoading(true);
      setError("");

      const response = await getAnalysis(id);

      setUploadId(id);

      setDescription(
        response.description || "No description available."
      );

      // Clear the current image preview because
      // this action retrieves the saved description,
      // not the original image file.
      if (preview) {
        URL.revokeObjectURL(preview);
      }

      setPreview(null);
      setSelectedFile(null);

    } catch (err) {
      console.error(
        "Retrieval error:",
        err.response?.data || err
      );

      setError(
        getErrorMessage(
          err,
          "Unable to retrieve the saved analysis."
        )
      );
    } finally {
      setLoading(false);
    }
  };

  // ----------------------------------
  // 5. Render application
  // ----------------------------------

  return (
    <div className="app">

      {/* Header */}

      <header className="header">

        <div className="brand">

          <div className="brand-icon">✚</div>

          <div>
            <h2>ChestX AI</h2>
            <span>Educational Imaging Assistant</span>
          </div>

        </div>

        <div className="header-status">
          <span className="status-dot"></span>
          FastAPI integration enabled
        </div>

      </header>


      <main className="main-container">

        {/* Welcome section */}

        <section className="welcome">

          <p className="eyebrow">
            AI-POWERED IMAGE EXPLORATION
          </p>

          <h1>Chest X-ray Analysis</h1>

          <p>
            Upload a chest X-ray image to generate an AI-assisted,
            educational description of its visible features.
          </p>

        </section>


        <section className="dashboard-grid">

          {/* --------------------------------
              Upload panel
          -------------------------------- */}

          <div className="panel upload-panel">

            <div className="panel-heading">

              <div>
                <h3>Upload X-ray</h3>
                <p>Select a chest X-ray image to get started.</p>
              </div>

              <span className="step-number">01</span>

            </div>


            {/* File selection */}

            <label className="upload-area">

              <input
                type="file"
                accept="image/jpeg,image/png"
                onChange={handleFileChange}
                hidden
                disabled={loading}
              />

              <div className="upload-icon">↑</div>

              <h3>Choose an image</h3>

              <p>Click here to browse your files</p>

              <span>JPEG or PNG · Maximum 10 MB</span>

            </label>


            {/* Selected filename */}

            {selectedFile && (

              <div className="selected-file">

                <span>Selected image</span>

                <strong>{selectedFile.name}</strong>

              </div>

            )}


            {/* Image preview */}

            <div className="preview-section">

              <h4>Image Preview</h4>

              {preview ? (

                <img
                  src={preview}
                  alt="Selected chest X-ray"
                  className="xray-preview"
                />

              ) : (

                <div className="empty-preview">
                  Your uploaded image will appear here.
                </div>

              )}

            </div>


            {/* Analyze button */}

            <button
              className="analyze-button"
              onClick={handleAnalyze}
              disabled={!selectedFile || loading}
            >

              {loading
                ? "Processing..."
                : "Analyze Image"}

            </button>


            {/* Error message */}

            {error && (

              <div className="error-message" role="alert">
                {error}
              </div>

            )}


            {/* Upload ID */}

            {uploadId && (

              <div className="selected-file">

                <span>Upload ID</span>

                <strong>{uploadId}</strong>

              </div>

            )}

          </div>


          {/* --------------------------------
              AI Description panel
          -------------------------------- */}

          <div className="panel results-panel">

            <div className="panel-heading">

              <div>
                <h3>AI Description</h3>
                <p>Educational image description</p>
              </div>

              <span className="step-number">02</span>

            </div>


            {loading ? (

              <div className="empty-results">

                <div className="result-icon">⟳</div>

                <h3>Analyzing image...</h3>

                <p>
                  Please wait while the AI model processes
                  your uploaded image.
                </p>

              </div>

            ) : description ? (

              <div className="description-container">

                <h3>Generated Description</h3>

                <p className="description-text">
                  {description}
                </p>

              </div>

            ) : (

              <div className="empty-results">

                <div className="result-icon">✧</div>

                <h3>Awaiting analysis</h3>

                <p>
                  Your AI-generated description will appear
                  here after image analysis.
                </p>

              </div>

            )}


            {/* Educational disclaimer */}

            <div className="disclaimer">

              <strong>Important notice</strong>

              <p>
                This application is an educational demonstration.
                AI-generated descriptions are unverified and must
                not be used for medical diagnosis or treatment decisions.
              </p>

            </div>

          </div>

        </section>


        {/* --------------------------------
            Persistent Analysis History
        -------------------------------- */}

        <section className="panel history-panel">

          <div className="panel-heading">

            <div>
              <h3>Analysis History</h3>
              <p>Previously analyzed images stored in MongoDB.</p>
            </div>

            <span className="step-number">03</span>

          </div>


          {historyLoading ? (

            <div className="empty-history">
              Loading analysis history...
            </div>

          ) : history.length === 0 ? (

            <div className="empty-history">
              No analysis history available yet.
            </div>

          ) : (

            history.map((item) => (

              <div
                className="history-item"
                key={item.upload_id}
              >

                <div>

                  <strong>
                    {item.original_filename ||
                      item.filename ||
                      item.stored_filename ||
                      "Uploaded X-ray"}
                  </strong>

                  <p>{item.upload_id}</p>

                  <span>{item.status || "uploaded"}</span>

                </div>


                <button
                  className="history-button"
                  onClick={() =>
                    handleRetrieveAnalysis(item.upload_id)
                  }
                  disabled={loading}
                >
                  View Analysis
                </button>

              </div>

            ))

          )}

        </section>

      </main>


      {/* Footer */}

      <footer className="footer">
        ChestX AI · Educational demonstration only
      </footer>

    </div>
  );
}

export default App;
