
import React, { useState, useEffect } from "react";
import "./App.css";
import Auth from "./Auth";

import {
  uploadXray,
  analyzeXray,
  getAnalysis,
  getAllAnalyses,
  getXrayImage,
  getCurrentUser,
  getToken,
  removeToken,
} from "./services/api";

// ----------------------------------
// Convert API errors into readable text
// ----------------------------------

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

// ----------------------------------
// Format upload timestamps
// ----------------------------------

const formatUploadDate = (value) => {
  if (!value) return "Date unavailable";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return "Date unavailable";
  }

  return date.toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  });
};

// ----------------------------------
// History thumbnail component
// ----------------------------------

function HistoryThumbnail({ uploadId }) {
  const [imageUrl, setImageUrl] = useState("");
  const [imageError, setImageError] = useState(false);

  useEffect(() => {
    let cancelled = false;
    let objectUrl = null;

    const loadThumbnail = async () => {
      try {
        const imageBlob = await getXrayImage(uploadId);

        if (cancelled) return;

        objectUrl = URL.createObjectURL(imageBlob);
        setImageUrl(objectUrl);
      } catch (err) {
        console.error("Thumbnail loading error:", uploadId, err);

        if (!cancelled) {
          setImageError(true);
        }
      }
    };

    loadThumbnail();

    return () => {
      cancelled = true;

      if (objectUrl) {
        URL.revokeObjectURL(objectUrl);
      }
    };
  }, [uploadId]);

  if (imageError) {
    return (
      <div className="history-thumbnail-placeholder">
        No image
      </div>
    );
  }

  if (!imageUrl) {
    return (
      <div className="history-thumbnail-placeholder">
        Loading...
      </div>
    );
  }

  return (
    <img
      src={imageUrl}
      alt="Chest X-ray thumbnail"
      className="history-thumbnail"
    />
  );
}

// ==================================
// MAIN APPLICATION
// ==================================

function App() {
  // ----------------------------------
  // Authentication state
  // ----------------------------------

  const [user, setUser] = useState(null);
  const [authChecking, setAuthChecking] = useState(true);

  // ----------------------------------
  // X-ray application state
  // ----------------------------------

  const [selectedFile, setSelectedFile] = useState(null);
  const [preview, setPreview] = useState(null);

  const [uploadId, setUploadId] = useState(null);
  const [description, setDescription] = useState("");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  // ----------------------------------
  // Analysis history state
  // ----------------------------------

  const [history, setHistory] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);

  // ----------------------------------
  // Restore authenticated session
  // ----------------------------------

  useEffect(() => {
    let cancelled = false;

    const restoreSession = async () => {
      const token = getToken();

      if (!token) {
        if (!cancelled) {
          setAuthChecking(false);
        }
        return;
      }

      try {
        const response = await getCurrentUser();

        if (!cancelled) {
          setUser(response.user || response);
        }
      } catch (err) {
        console.error("Session restoration failed:", err);

        if (!cancelled) {
          removeToken();
          setUser(null);
        }
      } finally {
        if (!cancelled) {
          setAuthChecking(false);
        }
      }
    };

    restoreSession();

    return () => {
      cancelled = true;
    };
  }, []);

  // ----------------------------------
  // Fetch user-specific history
  // ----------------------------------

  const fetchHistory = async () => {
    try {
      setHistoryLoading(true);

      const response = await getAllAnalyses();

      setHistory(response.analyses || []);
    } catch (err) {
      console.error("History loading error:", err);

      setError(
        getErrorMessage(err, "Unable to load analysis history.")
      );
    } finally {
      setHistoryLoading(false);
    }
  };

  // Load history only after authentication
  useEffect(() => {
    if (user) {
      fetchHistory();
    } else {
      setHistory([]);
      setHistoryLoading(false);
    }
  }, [user]);

  // ----------------------------------
  // Successful login
  // ----------------------------------

  const handleLogin = (loggedInUser) => {
    setUser(loggedInUser);
    setError("");
  };

  // ----------------------------------
  // Logout
  // ----------------------------------

  const handleLogout = () => {
    removeToken();

    if (preview) {
      URL.revokeObjectURL(preview);
    }

    setUser(null);
    setSelectedFile(null);
    setPreview(null);
    setUploadId(null);
    setDescription("");
    setHistory([]);
    setError("");
    setLoading(false);
  };

  // ----------------------------------
  // Select and validate X-ray image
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

    if (preview) {
      URL.revokeObjectURL(preview);
    }

    setSelectedFile(file);
    setPreview(URL.createObjectURL(file));

    setUploadId(null);
    setDescription("");
  };

  // ----------------------------------
  // Upload and analyze X-ray image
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

      // Step 1: Upload image to FastAPI
      const uploadResponse = await uploadXray(selectedFile);

      const id = uploadResponse.upload_id;

      if (!id) {
        throw new Error(
          "Upload succeeded but no upload ID was returned."
        );
      }

      setUploadId(id);

      // Step 2: Generate AI description using Groq
      const analysisResponse = await analyzeXray(id);

      if (!analysisResponse.description) {
        throw new Error(
          "The AI model did not return a description."
        );
      }

      setDescription(analysisResponse.description);

      // Step 3: Refresh MongoDB history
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
  // Retrieve previously saved analysis
  // ----------------------------------

  const handleRetrieveAnalysis = async (id) => {
    let newImageUrl = null;

    try {
      setLoading(true);
      setError("");

      // Step 1: Retrieve saved description
      const response = await getAnalysis(id);

      setUploadId(id);

      setDescription(
        response.description || "No description available."
      );

      // Step 2: Retrieve original X-ray image
      const imageBlob = await getXrayImage(id);

      // Step 3: Create browser preview URL
      newImageUrl = URL.createObjectURL(imageBlob);

      // Step 4: Release previous preview URL
      if (preview) {
        URL.revokeObjectURL(preview);
      }

      // Step 5: Display retrieved image
      setPreview(newImageUrl);
      setSelectedFile(null);
    } catch (err) {
      if (newImageUrl) {
        URL.revokeObjectURL(newImageUrl);
      }

      console.error(
        "Retrieval error:",
        err.response?.data || err
      );

      setError(
        getErrorMessage(
          err,
          "Unable to retrieve the saved analysis or image."
        )
      );
    } finally {
      setLoading(false);
    }
  };

  // ==================================
  // RENDER: SESSION CHECK
  // ==================================

  if (authChecking) {
    return (
      <div className="auth-container">
        <div className="auth-card">
          <h2>Loading PulmoVision AI...</h2>
          <p>Verifying your authentication session.</p>
        </div>
      </div>
    );
  }

  // ==================================
  // RENDER: LOGIN / REGISTRATION
  // ==================================

  if (!user) {
    return <Auth onLogin={handleLogin} />;
  }

  // ==================================
  // RENDER: AUTHENTICATED DASHBOARD
  // ==================================

  return (
    <div className="app">

      {/* Header */}

      <header className="header">

        <div className="brand">
          <div className="brand-icon">✚</div>

          <div>
            <h2>PulmoVision AI</h2>
            <span>Educational Imaging Assistant</span>
          </div>
        </div>

        <div className="header-status">
          <span className="status-dot"></span>
          FastAPI integration enabled
        </div>

        <div className="user-session">

          <div className="user-info">
            <strong>{user.name}</strong>
            <span>{user.email}</span>
          </div>

          <button
            className="logout-button"
            onClick={handleLogout}
            disabled={loading}
          >
            Logout
          </button>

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

          {/* Upload panel */}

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
              {loading ? "Processing..." : "Analyze Image"}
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

          {/* AI Description panel */}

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

        {/* Persistent Analysis History */}

        <section className="panel history-panel">

          <div className="history-heading">

            <div>
              <h3>Analysis History</h3>

              <p>
                Your previously uploaded images stored in MongoDB.
              </p>
            </div>

            <div className="history-actions">

              <span className="step-number">03</span>

              <button
                className="refresh-button"
                onClick={fetchHistory}
                disabled={historyLoading}
              >
                {historyLoading
                  ? "Refreshing..."
                  : "↻ Refresh History"}
              </button>

            </div>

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

                {/* Original X-ray thumbnail */}

                <HistoryThumbnail uploadId={item.upload_id} />

                {/* Upload details */}

                <div className="history-details">

                  <strong>
                    {item.original_filename ||
                      item.filename ||
                      item.stored_filename ||
                      "Uploaded X-ray"}
                  </strong>

                  <p className="history-id">
                    Upload ID: {item.upload_id}
                  </p>

                  <p className="history-date">
                    Uploaded: {formatUploadDate(item.uploaded_at)}
                  </p>

                  <span>
                    {item.status || "uploaded"}
                  </span>

                </div>

                {/* Retrieve saved analysis */}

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
        PulmoVision AI · Educational demonstration only
      </footer>

    </div>
  );
}

export default App;
