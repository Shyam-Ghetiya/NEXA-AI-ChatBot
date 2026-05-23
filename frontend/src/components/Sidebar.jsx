import React from 'react';

export default function Sidebar({ 
    currentUserEmail, 
    chats, 
    currentThreadId, 
    onNewChat, 
    onLoadChat, 
    onDeleteChat, 
    onLogout 
}) {
    const firstChar = currentUserEmail ? currentUserEmail.charAt(0).toUpperCase() : "U";

    const formatChatTitle = (title) => {
        let lowerTitle = title.toLowerCase();
        let buttonText = title;
        
        if (lowerTitle.includes("new chat")) {
            // Keep text as is
        } else if (lowerTitle.includes("code") || lowerTitle.includes("python") || lowerTitle.includes("programming")) {
            buttonText = "💻 " + buttonText;
        } else if (lowerTitle.includes("math") || lowerTitle.includes("calculate") || lowerTitle.includes("number")) {
            buttonText = "🔢 " + buttonText;
        } else if (lowerTitle.includes("help") || lowerTitle.includes("question") || lowerTitle.includes("how")) {
            buttonText = "❓ " + buttonText;
        } else {
            buttonText = "💭 " + buttonText;
        }

        return buttonText;
    };

    return (
        <div className="sidebar" id="app-sidebar">
            <button className="new-chat-btn" onClick={onNewChat}>
                <svg stroke="currentColor" fill="none" strokeWidth="2" viewBox="0 0 24 24" strokeLinecap="round" strokeLinejoin="round" height="1em" width="1em" xmlns="http://www.w3.org/2000/svg">
                    <line x1="12" y1="5" x2="12" y2="19"></line>
                    <line x1="5" y1="12" x2="19" y2="12"></line>
                </svg>
                New chat
            </button>
            <div className="history-list" id="history-list">
                {chats.map(chat => {
                    const isActive = chat.thread_id === currentThreadId;
                    const titleText = formatChatTitle(chat.last_message);
                    const displayText = isActive ? "👉 " + titleText : titleText;

                    return (
                        <div key={chat.thread_id} className={`history-item ${isActive ? 'active' : ''}`}>
                            <span 
                                onClick={() => onLoadChat(chat.thread_id)} 
                                style={{flex: 1, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap'}}
                            >
                                {displayText}
                            </span>
                            <button 
                                className="delete-btn" 
                                onClick={(e) => {
                                    e.stopPropagation();
                                    onDeleteChat(chat.thread_id);
                                }}
                            >
                                🗑️
                            </button>
                        </div>
                    );
                })}
            </div>
            
            <div className="sidebar-footer">
                <div className="user-info">
                    <div className="user-avatar" id="user-avatar-letter">{firstChar}</div>
                    <div className="user-details">
                        <div className="user-email" id="sidebar-user-email">{currentUserEmail || "user@email.com"}</div>
                    </div>
                </div>
                <button className="logout-btn" onClick={onLogout}>
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                        <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"></path>
                        <polyline points="16 17 21 12 16 7"></polyline>
                        <line x1="21" y1="12" x2="9" y2="12"></line>
                    </svg>
                    Logout
                </button>
            </div>
        </div>
    );
}
