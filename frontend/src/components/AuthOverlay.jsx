import React, { useState } from 'react';

const API_BASE = "http://localhost:8000";

export default function AuthOverlay({ onLoginSuccess }) {
    const [tab, setTab] = useState('login');
    const [error, setError] = useState('');
    const [loading, setLoading] = useState(false);

    const [loginEmail, setLoginEmail] = useState('');
    const [loginPassword, setLoginPassword] = useState('');

    const [registerEmail, setRegisterEmail] = useState('');
    const [registerPassword, setRegisterPassword] = useState('');
    const [registerConfirm, setRegisterConfirm] = useState('');

    const handleLogin = async () => {
        if (!loginEmail || !loginPassword) {
            setError("Please fill in both email and password.");
            return;
        }

        setLoading(true);
        setError('');

        try {
            const res = await fetch(`${API_BASE}/login`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ email: loginEmail, password: loginPassword })
            });

            const data = await res.json();

            if (!res.ok) {
                setError(data.detail || "Login failed.");
                return;
            }

            onLoginSuccess(data.token, data.email);
        } catch (err) {
            setError("Network error. Please check if the server is running.");
        } finally {
            setLoading(false);
        }
    };

    const handleRegister = async () => {
        if (!registerEmail || !registerPassword || !registerConfirm) {
            setError("Please fill in all fields.");
            return;
        }
        if (!registerEmail.includes("@") || !registerEmail.includes(".")) {
            setError("Please enter a valid email address.");
            return;
        }
        if (registerPassword.length < 4) {
            setError("Password must be at least 4 characters.");
            return;
        }
        if (registerPassword !== registerConfirm) {
            setError("Passwords do not match.");
            return;
        }

        setLoading(true);
        setError('');

        try {
            const res = await fetch(`${API_BASE}/register`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ email: registerEmail, password: registerPassword })
            });

            const data = await res.json();

            if (!res.ok) {
                setError(data.detail || "Registration failed.");
                return;
            }

            onLoginSuccess(data.token, data.email);
        } catch (err) {
            setError("Network error. Please check if the server is running.");
        } finally {
            setLoading(false);
        }
    };

    const handleKeyPress = (e, action) => {
        if (e.key === "Enter") {
            if (action === 'login') handleLogin();
            else handleRegister();
        }
    };

    return (
        <div className="auth-overlay">
            <div className="auth-container">
                <div className="auth-logo">
                    <div className="logo-icon">AI</div>
                    <h1>AI Assistant</h1>
                    <p>Your intelligent chatbot companion</p>
                </div>
                <div className="auth-card">
                    <div className="auth-tabs">
                        <button 
                            className={`auth-tab ${tab === 'login' ? 'active' : ''}`} 
                            onClick={() => { setTab('login'); setError(''); }}
                        >
                            Login
                        </button>
                        <button 
                            className={`auth-tab ${tab === 'register' ? 'active' : ''}`} 
                            onClick={() => { setTab('register'); setError(''); }}
                        >
                            Register
                        </button>
                    </div>

                    <div className={`auth-error ${error ? 'show' : ''}`}>{error}</div>

                    {tab === 'login' ? (
                        <div id="login-form">
                            <div className="auth-field">
                                <label>Email</label>
                                <input 
                                    type="text" 
                                    placeholder="Enter your email" 
                                    autoComplete="email"
                                    value={loginEmail}
                                    onChange={e => setLoginEmail(e.target.value)}
                                    onKeyPress={e => handleKeyPress(e, 'login')}
                                />
                            </div>
                            <div className="auth-field">
                                <label>Password</label>
                                <input 
                                    type="password" 
                                    placeholder="Enter your password" 
                                    autoComplete="current-password"
                                    value={loginPassword}
                                    onChange={e => setLoginPassword(e.target.value)}
                                    onKeyPress={e => handleKeyPress(e, 'login')}
                                />
                            </div>
                            <button className="auth-submit" disabled={loading} onClick={handleLogin}>
                                {loading ? "Signing in..." : "Sign In"}
                            </button>
                        </div>
                    ) : (
                        <div id="register-form">
                            <div className="auth-field">
                                <label>Email</label>
                                <input 
                                    type="text" 
                                    placeholder="Enter your email" 
                                    autoComplete="email"
                                    value={registerEmail}
                                    onChange={e => setRegisterEmail(e.target.value)}
                                    onKeyPress={e => handleKeyPress(e, 'register')}
                                />
                            </div>
                            <div className="auth-field">
                                <label>Password</label>
                                <input 
                                    type="password" 
                                    placeholder="Create a password (min 4 chars)" 
                                    autoComplete="new-password"
                                    value={registerPassword}
                                    onChange={e => setRegisterPassword(e.target.value)}
                                    onKeyPress={e => handleKeyPress(e, 'register')}
                                />
                            </div>
                            <div className="auth-field">
                                <label>Confirm Password</label>
                                <input 
                                    type="password" 
                                    placeholder="Confirm your password" 
                                    autoComplete="new-password"
                                    value={registerConfirm}
                                    onChange={e => setRegisterConfirm(e.target.value)}
                                    onKeyPress={e => handleKeyPress(e, 'register')}
                                />
                            </div>
                            <button className="auth-submit" disabled={loading} onClick={handleRegister}>
                                {loading ? "Creating account..." : "Create Account"}
                            </button>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}
