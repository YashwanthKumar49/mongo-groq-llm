
import React, { useState } from "react";
import { registerUser, loginUser, saveToken } from "./services/api";

function Auth({ onLogin }) {
  const [isLogin, setIsLogin] = useState(true);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [showPassword, setShowPassword] = useState(false);

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError("");
    setSuccess("");
    setLoading(true);

    try {
      if (isLogin) {
        const response = await loginUser({
          email: email.trim(),
          password,
        });

        saveToken(response.access_token);
        onLogin(response.user);
      } else {
        const response = await registerUser({
          name: name.trim(),
          email: email.trim(),
          password,
        });

        setSuccess(
          response.message || "Account created successfully. Please sign in."
        );

        setIsLogin(true);
        setPassword("");
      }
    } catch (err) {
      const detail = err.response?.data?.detail;

      setError(
        Array.isArray(detail)
          ? detail.map((item) => item.msg || "Invalid input").join(", ")
          : typeof detail === "string"
            ? detail
            : "Unable to complete your request. Please try again."
      );
    } finally {
      setLoading(false);
    }
  };

  const switchMode = () => {
    setIsLogin(!isLogin);
    setError("");
    setSuccess("");
    setPassword("");
  };

  return (
    <div className="auth-page">

      {/* Left brand panel */}

      <section className="auth-visual">

        <div className="auth-brand">
          <div className="brand-symbol">
            <span>✚</span>
          </div>

          <div>
            <h1>PulmoVision AI</h1>
            <p>INTELLIGENT IMAGING PLATFORM</p>
          </div>
        </div>

        <div className="visual-content">

          <span className="visual-eyebrow">
            AI-POWERED IMAGE EXPLORATION
          </span>

          <h2>
            A smarter way to explore
            <span> medical imaging.</span>
          </h2>

          <p className="visual-description">
            Bring your imaging workflow together with secure
            uploads, AI-generated educational insights and
            organised analysis history.
          </p>

          <div className="visual-features">

            <div className="visual-feature">
              <div className="feature-icon">✧</div>
              <div>
                <strong>AI-assisted insights</strong>
                <span>Explore generated image descriptions.</span>
              </div>
            </div>

            <div className="visual-feature">
              <div className="feature-icon">⌑</div>
              <div>
                <strong>Secure workspace</strong>
                <span>Authenticated access to your records.</span>
              </div>
            </div>

            <div className="visual-feature">
              <div className="feature-icon">◷</div>
              <div>
                <strong>Organised history</strong>
                <span>Return to your previously uploaded images.</span>
              </div>
            </div>

          </div>

          <div className="visual-art">
            <div className="art-circle art-circle-one"></div>
            <div className="art-circle art-circle-two"></div>

            <div className="art-card">
              <div className="art-card-top">
                <span>IMAGING WORKSPACE</span>
                <span className="art-status">● READY</span>
              </div>

              <div className="art-image">
                <div className="art-lung art-lung-left"></div>
                <div className="art-lung art-lung-right"></div>
                <div className="art-spine"></div>
                <div className="art-rib art-rib-one"></div>
                <div className="art-rib art-rib-two"></div>
                <div className="art-rib art-rib-three"></div>
              </div>

              <div className="art-card-footer">
                <span>AI imaging workspace</span>
                <span>Educational insights</span>
              </div>
            </div>
          </div>

        </div>

        <div className="visual-footer">
          <span>© 2026 PulmoVision AI</span>
          <span>Built for intelligent imaging workflows</span>
        </div>

      </section>

      {/* Right authentication panel */}

      <section className="auth-form-panel">

        <div className="auth-form-wrapper">

          <div className="mobile-brand">
            <span>✚</span>
            PulmoVision AI
          </div>

          <div className="form-heading">

            <div className="form-icon">
              {isLogin ? "↗" : "+"}
            </div>

            <h2>
              {isLogin ? "Welcome back" : "Create your account"}
            </h2>

            <p>
              {isLogin
                ? "Sign in to access your secure imaging workspace."
                : "Join PulmoVision AI and set up your workspace."}
            </p>

          </div>

          <form onSubmit={handleSubmit}>

            {!isLogin && (
              <div className="auth-field">
                <label htmlFor="full-name">Full name</label>

                <input
                  id="full-name"
                  type="text"
                  placeholder="Enter your full name"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  minLength={2}
                  maxLength={80}
                  autoComplete="name"
                  required
                />
              </div>
            )}

            <div className="auth-field">
              <label htmlFor="email">Email address</label>

              <input
                id="email"
                type="email"
                placeholder="you@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                autoComplete="email"
                required
              />
            </div>

            <div className="auth-field">
              <label htmlFor="password">Password</label>

              <div className="password-wrapper">
                <input
                  id="password"
                  type={showPassword ? "text" : "password"}
                  placeholder="Enter your password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  autoComplete={
                    isLogin ? "current-password" : "new-password"
                  }
                  minLength={8}
                  maxLength={72}
                  required
                />

                <button
                  type="button"
                  className="password-toggle"
                  onClick={() => setShowPassword(!showPassword)}
                >
                  {showPassword ? "Hide" : "Show"}
                </button>
              </div>
            </div>

            {error && (
              <div className="auth-error" role="alert">
                {error}
              </div>
            )}

            {success && (
              <div className="auth-success" role="status">
                {success}
              </div>
            )}

            <button
              type="submit"
              className="auth-submit"
              disabled={loading}
            >
              {loading
                ? "Please wait..."
                : isLogin
                  ? "Sign in to your account"
                  : "Create account"}

              {!loading && <span>→</span>}
            </button>

          </form>

          <div className="auth-switch">
            {isLogin
              ? "Don't have an account?"
              : "Already have an account?"}

            <button type="button" onClick={switchMode}>
              {isLogin ? "Create an account" : "Sign in"}
            </button>
          </div>

          <div className="auth-security">
            <span>♧</span>
            Your account is protected by authenticated access.
          </div>

          <div className="auth-legal">
            PulmoVision AI provides educational AI-generated
            descriptions only. It is not a medical diagnostic
            or treatment tool.
          </div>

        </div>

      </section>

    </div>
  );
}

export default Auth;
