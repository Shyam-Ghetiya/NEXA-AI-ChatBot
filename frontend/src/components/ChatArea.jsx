import React, { useState, useRef, useEffect } from 'react';
import { marked } from 'marked';

// Configure marked
marked.setOptions({
    breaks: true,
    gfm: true
});

export default function ChatArea({
    messages,
    chatTitle,
    statusBadges,
    loadingText,
    onSendMessage,
    onPdfUpload,
    onOpenMysql,
    onOpenMongo
}) {
    const [input, setInput] = useState('');
    const [dropdownOpen, setDropdownOpen] = useState(false);
    const fileInputRef = useRef(null);
    const chatContainerRef = useRef(null);
    const dropdownRef = useRef(null);

    // Auto-scroll to bottom when messages change
    useEffect(() => {
        if (chatContainerRef.current) {
            chatContainerRef.current.scrollTop = chatContainerRef.current.scrollHeight;
        }
    }, [messages, loadingText]);

    // Close dropdown on click outside
    useEffect(() => {
        const handleClickOutside = (event) => {
            if (dropdownRef.current && !dropdownRef.current.contains(event.target)) {
                setDropdownOpen(false);
            }
        };
        document.addEventListener('click', handleClickOutside);
        return () => document.removeEventListener('click', handleClickOutside);
    }, []);

    const handleSend = () => {
        if (!input.trim()) return;
        onSendMessage(input.trim());
        setInput('');
    };

    const handleKeyPress = (e) => {
        if (e.key === 'Enter') {
            handleSend();
        }
    };

    const triggerPdfUpload = () => {
        setDropdownOpen(false);
        setTimeout(() => {
            if (fileInputRef.current) fileInputRef.current.click();
        }, 150);
    };

    const handleFileChange = (e) => {
        const file = e.target.files[0];
        if (file) {
            onPdfUpload(file);
        }
        e.target.value = ''; // Reset input
    };

    const renderMessageContent = (msg) => {
        if (msg.role === 'user' || msg.role === 'human') {
            return msg.content.replace(/\n/g, '<br>');
        } else {
            // Check if it's the temporary status message from streaming
            if (msg.isStatus) {
                return `<em style="color:var(--text-muted)">${msg.content}</em>`;
            }
            try {
                return marked.parse(msg.content);
            } catch(e) {
                return msg.content.replace(/\n/g, '<br>');
            }
        }
    };

    return (
        <div className="main-chat" id="app-main">
            <div className="chat-header">
                <span id="chat-header-title">{chatTitle}</span>
                <div className="status-badges" id="status-badges">
                    {statusBadges.map((src, i) => {
                        const labels = { pdf: "📄 PDF", mysql: "🐬 MySQL", mongodb: "🍃 MongoDB" };
                        return (
                            <span key={i} className="status-badge">
                                {labels[src] || src}
                            </span>
                        );
                    })}
                </div>
            </div>
            
            <div className="chat-container" id="chat-container" ref={chatContainerRef}>
                {messages.length === 0 ? (
                    <div className="empty-state">
                        Welcome to the chatbot!<br/>How can I help you today?
                    </div>
                ) : (
                    messages.map((msg, idx) => {
                        // Skip empty messages
                        if (!msg.content || typeof msg.content !== 'string' || msg.content.trim() === '') return null;

                        const isUser = msg.role === 'human' || msg.role === 'user';
                        return (
                            <div key={idx} className={`message ${isUser ? 'user' : 'bot'}`}>
                                <div className="avatar">{isUser ? 'U' : 'AI'}</div>
                                <div 
                                    className="content" 
                                    dangerouslySetInnerHTML={{ __html: renderMessageContent(msg) }} 
                                />
                            </div>
                        );
                    })
                )}
            </div>
            
            <div className="loading" id="loading" style={{ display: loadingText ? 'block' : 'none' }}>
                {loadingText || "Assistant is typing..."}
            </div>

            <div className="input-area">
                <div className="input-box">
                    <div className="plus-container" ref={dropdownRef}>
                        <button 
                            className="plus-btn" 
                            title="Connect Data Source" 
                            onClick={(e) => { e.stopPropagation(); setDropdownOpen(!dropdownOpen); }}
                        >
                            <svg viewBox="0 0 24 24" strokeLinecap="round" strokeLinejoin="round">
                                <circle cx="12" cy="12" r="10"></circle>
                                <line x1="12" y1="8" x2="12" y2="16"></line>
                                <line x1="8" y1="12" x2="16" y2="12"></line>
                            </svg>
                        </button>
                        <div className={`plus-dropdown ${dropdownOpen ? 'show' : ''}`} id="plus-dropdown">
                            <div className="plus-dropdown-item" onClick={triggerPdfUpload}>
                                <span className="icon">📄</span> Upload PDF
                            </div>
                            <div className="plus-dropdown-item" onClick={() => { setDropdownOpen(false); onOpenMysql(); }}>
                                <span className="icon">🐬</span> Connect MySQL
                            </div>
                            <div className="plus-dropdown-item" onClick={() => { setDropdownOpen(false); onOpenMongo(); }}>
                                <span className="icon">🍃</span> Connect MongoDB
                            </div>
                        </div>
                        <input 
                            type="file" 
                            id="pdf-upload-input" 
                            accept=".pdf" 
                            ref={fileInputRef} 
                            onChange={handleFileChange} 
                        />
                    </div>
                    <input 
                        type="text" 
                        id="chat-input" 
                        placeholder="Send a message..." 
                        value={input}
                        onChange={e => setInput(e.target.value)}
                        onKeyPress={handleKeyPress}
                    />
                    <button className="send-btn" onClick={handleSend}>
                        <svg viewBox="0 0 24 24"><path d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z"></path></svg>
                    </button>
                </div>
            </div>
        </div>
    );
}
