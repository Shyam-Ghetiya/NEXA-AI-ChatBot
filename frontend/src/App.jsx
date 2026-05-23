import React, { useState, useEffect } from 'react';
import AuthOverlay from './components/AuthOverlay';
import Sidebar from './components/Sidebar';
import ChatArea from './components/ChatArea';
import Modals from './components/Modals';

const API_BASE = "http://localhost:8000";

function App() {
    const [authToken, setAuthToken] = useState(localStorage.getItem("chatbot_token"));
    const [currentUserEmail, setCurrentUserEmail] = useState(null);
    const [isAuthChecking, setIsAuthChecking] = useState(true);

    const [chats, setChats] = useState([]);
    const [currentThreadId, setCurrentThreadId] = useState(localStorage.getItem("chatbot_thread_id") || null);
    const [chatTitle, setChatTitle] = useState("New Chat");
    const [messages, setMessages] = useState([]);
    const [loadingText, setLoadingText] = useState("");
    const [statusBadges, setStatusBadges] = useState([]);

    const [isMysqlOpen, setIsMysqlOpen] = useState(false);
    const [isMongoOpen, setIsMongoOpen] = useState(false);
    const [deleteConfirm, setDeleteConfirm] = useState(null); // thread_id to delete, or null

    // Helpers
    const getAuthHeaders = () => ({
        'Authorization': `Bearer ${authToken}`,
        'Content-Type': 'application/json'
    });

    const getAuthHeadersOnly = () => ({
        'Authorization': `Bearer ${authToken}`
    });

    // Check Auth on Mount
    useEffect(() => {
        const checkAuth = async () => {
            if (authToken) {
                try {
                    const res = await fetch(`${API_BASE}/me`, {
                        headers: { 'Authorization': `Bearer ${authToken}` }
                    });
                    if (res.ok) {
                        const data = await res.json();
                        setCurrentUserEmail(data.email);
                        setIsAuthChecking(false);
                        return;
                    }
                } catch (e) { console.error(e); }
            }
            // Failed or no token
            setAuthToken(null);
            localStorage.removeItem("chatbot_token");
            setIsAuthChecking(false);
        };
        checkAuth();
    }, [authToken]);

    // Persist currentThreadId to localStorage
    useEffect(() => {
        if (currentThreadId) {
            localStorage.setItem("chatbot_thread_id", currentThreadId);
        } else {
            localStorage.removeItem("chatbot_thread_id");
        }
    }, [currentThreadId]);

    // Initial Load once authenticated
    useEffect(() => {
        if (!isAuthChecking && authToken) {
            loadHistory();
            refreshStatusBadges();
            // Restore previous chat if there was one
            const savedThread = localStorage.getItem("chatbot_thread_id");
            if (savedThread) {
                loadChat(savedThread);
            }
        }
    }, [isAuthChecking, authToken]);

    const handleLoginSuccess = (token, email) => {
        localStorage.setItem("chatbot_token", token);
        setAuthToken(token);
        setCurrentUserEmail(email);
    };

    const handleLogout = () => {
        setAuthToken(null);
        setCurrentUserEmail(null);
        setCurrentThreadId(null);
        setChats([]);
        setMessages([]);
        localStorage.removeItem("chatbot_token");
        localStorage.removeItem("chatbot_thread_id");
    };

    // ─── Data Sources ───
    const refreshStatusBadges = async () => {
        try {
            const res = await fetch(`${API_BASE}/datasource/status`);
            const data = await res.json();
            setStatusBadges(data.active_sources || []);
        } catch (e) { }
    };

    const handlePdfUpload = async (file) => {
        setLoadingText("Uploading & Indexing PDF...");
        const formData = new FormData();
        formData.append("file", file);

        try {
            const res = await fetch(`${API_BASE}/connect/pdf`, {
                method: 'POST',
                headers: getAuthHeadersOnly(),
                body: formData
            });
            const data = await res.json();
            
            if (data.status === 'success') {
                setMessages(prev => [...prev, { role: 'ai', content: `✅ ${data.message} Tools registered: ${data.tools.join(', ')}` }]);
                refreshStatusBadges();
            } else {
                setMessages(prev => [...prev, { role: 'ai', content: `❌ Upload failed: ${data.detail || 'Unknown error'}` }]);
            }
        } catch (err) {
            setMessages(prev => [...prev, { role: 'ai', content: "❌ Network error during PDF upload." }]);
        } finally {
            setLoadingText("");
        }
    };

    const handleConnectMysql = async (payload) => {
        setIsMysqlOpen(false);
        setLoadingText("Connecting to MySQL...");
        try {
            const res = await fetch(`${API_BASE}/connect/mysql`, {
                method: 'POST',
                headers: getAuthHeaders(),
                body: JSON.stringify(payload)
            });
            const data = await res.json();
            if (data.status === 'success') {
                setMessages(prev => [...prev, { role: 'ai', content: `✅ ${data.message} Tools: ${data.tools.join(', ')}` }]);
                refreshStatusBadges();
            } else {
                setMessages(prev => [...prev, { role: 'ai', content: `❌ MySQL connection failed: ${data.detail || 'Unknown error'}` }]);
            }
        } catch (err) {
            setMessages(prev => [...prev, { role: 'ai', content: "❌ Network error connecting to MySQL." }]);
        } finally {
            setLoadingText("");
        }
    };

    const handleConnectMongo = async (payload) => {
        setIsMongoOpen(false);
        setLoadingText("Connecting to MongoDB...");
        try {
            const res = await fetch(`${API_BASE}/connect/mongodb`, {
                method: 'POST',
                headers: getAuthHeaders(),
                body: JSON.stringify(payload)
            });
            const data = await res.json();
            if (data.status === 'success') {
                setMessages(prev => [...prev, { role: 'ai', content: `✅ ${data.message} Tools: ${data.tools.join(', ')}` }]);
                refreshStatusBadges();
            } else {
                setMessages(prev => [...prev, { role: 'ai', content: `❌ MongoDB connection failed: ${data.detail || 'Unknown error'}` }]);
            }
        } catch (err) {
            setMessages(prev => [...prev, { role: 'ai', content: "❌ Network error connecting to MongoDB." }]);
        } finally {
            setLoadingText("");
        }
    };

    // ─── Chat History ───
    const loadHistory = async () => {
        try {
            const res = await fetch(`${API_BASE}/chats`, { headers: getAuthHeadersOnly() });
            if (res.status === 401) { handleLogout(); return; }
            const data = await res.json();
            setChats(data);
        } catch (err) { console.error(err); }
    };

    const startNewChat = () => {
        setCurrentThreadId(null);
        setChatTitle("New Chat");
        setMessages([]);
        loadHistory();
    };

    const loadChat = async (threadId) => {
        setCurrentThreadId(threadId);
        setChatTitle("Loading...");
        try {
            const res = await fetch(`${API_BASE}/history/${threadId}`, { headers: getAuthHeadersOnly() });
            if (res.status === 401) { handleLogout(); return; }
            const data = await res.json();
            
            setChatTitle(data.title || `Thread: ${threadId}`);
            
            if (!data.messages || data.messages.length === 0) {
                setMessages([]);
            } else {
                const formattedMsgs = [];
                data.messages.forEach(msg => {
                    // Only include human and ai messages (skip tool messages)
                    if (msg.role !== 'human' && msg.role !== 'ai') return;
                    
                    let safeContent = msg.content;
                    
                    // Handle array content (LangChain multi-part messages)
                    if (Array.isArray(safeContent)) {
                        safeContent = safeContent
                            .filter(part => typeof part === 'string' || (part && part.type === 'text'))
                            .map(part => typeof part === 'string' ? part : part.text || '')
                            .join('');
                    }
                    
                    if (typeof safeContent !== 'string') {
                        try { safeContent = JSON.stringify(safeContent); }
                        catch (e) { safeContent = "[Complex Object]"; }
                    }
                    
                    // Skip truly empty messages (AI tool-call-only messages have empty content)
                    if (!safeContent || safeContent.trim() === '') return;
                    
                    formattedMsgs.push({ role: msg.role, content: safeContent });
                });
                setMessages(formattedMsgs);
            }
            loadHistory();
        } catch (err) {
            console.error("Failed to load chat", err);
        }
    };

    const deleteChat = async (threadId) => {
        setDeleteConfirm(threadId);
    };

    const confirmDelete = async () => {
        const threadId = deleteConfirm;
        setDeleteConfirm(null);
        if (!threadId) return;
        try {
            await fetch(`${API_BASE}/chats/${threadId}`, {
                method: 'DELETE',
                headers: getAuthHeadersOnly()
            });
            if (currentThreadId === threadId) {
                startNewChat();
            } else {
                loadHistory();
            }
        } catch(err) {
            console.error("Failed to delete", err);
        }
    };

    // ─── Streaming with typewriter effect ───
    // Groq is so fast that all tokens often arrive in a single ~20ms burst.
    // We buffer them and reveal gradually so the user sees a smooth token-by-token feel.
    const sendMessage = async (text) => {
        // Add user message
        const newMsg = { role: 'user', content: text };
        setMessages(prev => [...prev, newMsg]);
        setLoadingText("Assistant is typing...");

        try {
            const payload = {
                message: text,
                thread_id: currentThreadId || ""
            };

            const res = await fetch(`${API_BASE}/stream_chat`, {
                method: 'POST',
                headers: getAuthHeaders(),
                body: JSON.stringify(payload)
            });

            if (res.status === 401) {
                handleLogout();
                return;
            }

            setLoadingText("");

            const reader = res.body.getReader();
            const decoder = new TextDecoder("utf-8");

            let fullText = "";          // target text (everything received so far)
            let displayedText = "";     // what's currently shown to the user
            let buffer = "";
            let isFirstLoad = !currentThreadId;
            let streamDone = false;
            let typewriterRunning = false;

            // Add placeholder AI message
            setMessages(prev => [...prev, { role: 'ai', content: '', isStatus: false }]);

            // Typewriter loop: gradually reveals chars from fullText -> displayedText.
            // ~3 chars per frame at 60fps = ~180 chars/sec, feels natural like ChatGPT.
            const runTypewriter = () => {
                if (typewriterRunning) return;
                typewriterRunning = true;
                const tick = () => {
                    if (displayedText.length < fullText.length) {
                        const charsLeft = fullText.length - displayedText.length;
                        // Speed up if we have a big backlog so we don't lag too far behind
                        const step = charsLeft > 200 ? 6 : charsLeft > 80 ? 4 : 3;
                        displayedText = fullText.slice(0, displayedText.length + step);
                        const snapshot = displayedText;
                        setMessages(prev => {
                            const newArr = [...prev];
                            newArr[newArr.length - 1] = { role: 'ai', content: snapshot, isStatus: false };
                            return newArr;
                        });
                        requestAnimationFrame(tick);
                    } else if (!streamDone) {
                        // Caught up but stream still open - wait briefly for more chunks
                        setTimeout(tick, 30);
                    } else {
                        typewriterRunning = false;
                    }
                };
                requestAnimationFrame(tick);
            };

            const handleData = (data) => {
                if (data.type === 'thread_id') {
                    setCurrentThreadId(data.value);
                    if (isFirstLoad) setTimeout(loadHistory, 2500);
                } else if (data.type === 'status') {
                    // Status only shown while no chunks have arrived yet
                    if (!fullText) {
                        setMessages(prev => {
                            const newArr = [...prev];
                            newArr[newArr.length - 1] = { role: 'ai', content: data.value, isStatus: true };
                            return newArr;
                        });
                    }
                } else if (data.type === 'chunk') {
                    fullText += data.value;
                    runTypewriter();
                } else if (data.type === 'error') {
                    fullText += "\n\n[Connection Interrupted!]";
                    runTypewriter();
                }
            };

            while (true) {
                const { value, done } = await reader.read();
                if (done) break;

                buffer += decoder.decode(value, { stream: true });
                let lines = buffer.split('\n');
                buffer = lines.pop();

                for (let line of lines) {
                    if (!line.trim()) continue;
                    try { handleData(JSON.parse(line)); } catch (e) { }
                }
            }

            // Process any remaining buffer
            if (buffer.trim()) {
                try { handleData(JSON.parse(buffer)); } catch (e) { }
            }

            // Signal the typewriter that no more chunks are coming
            streamDone = true;

            // Wait for typewriter to finish revealing everything before returning
            while (displayedText.length < fullText.length) {
                await new Promise(r => setTimeout(r, 30));
            }

        } catch (err) {
            setMessages(prev => [...prev, { role: 'ai', content: "Sorry, a network error occurred while communicating with the server." }]);
            setLoadingText("");
        }
    };

    if (isAuthChecking) return <div style={{background: '#212121', height: '100vh'}} />;

    return (
        <>
            {!authToken ? (
                <AuthOverlay onLoginSuccess={handleLoginSuccess} />
            ) : (
                <>
                    <Sidebar 
                        currentUserEmail={currentUserEmail}
                        chats={chats}
                        currentThreadId={currentThreadId}
                        onNewChat={startNewChat}
                        onLoadChat={loadChat}
                        onDeleteChat={deleteChat}
                        onLogout={handleLogout}
                    />
                    <ChatArea 
                        messages={messages}
                        chatTitle={chatTitle}
                        statusBadges={statusBadges}
                        loadingText={loadingText}
                        onSendMessage={sendMessage}
                        onPdfUpload={handlePdfUpload}
                        onOpenMysql={() => setIsMysqlOpen(true)}
                        onOpenMongo={() => setIsMongoOpen(true)}
                    />
                    <Modals 
                        mysqlOpen={isMysqlOpen}
                        onCloseMysql={() => setIsMysqlOpen(false)}
                        onConnectMysql={handleConnectMysql}
                        mongoOpen={isMongoOpen}
                        onCloseMongo={() => setIsMongoOpen(false)}
                        onConnectMongo={handleConnectMongo}
                    />

                    {/* Delete Confirmation Modal */}
                    {deleteConfirm && (
                        <div className="modal-overlay show">
                            <div className="modal" style={{width: '360px'}}>
                                <h3>🗑️ Delete Chat</h3>
                                <p style={{color: 'var(--text-muted)', fontSize: '14px', lineHeight: '1.6'}}>Are you sure you want to delete this chat? This action cannot be undone.</p>
                                <div className="modal-actions">
                                    <button className="modal-btn cancel" onClick={() => setDeleteConfirm(null)}>Cancel</button>
                                    <button className="modal-btn" style={{background: '#ff5e5e', color: 'white', fontWeight: 500}} onClick={confirmDelete}>Delete</button>
                                </div>
                            </div>
                        </div>
                    )}
                </>
            )}
        </>
    );
}

export default App;
