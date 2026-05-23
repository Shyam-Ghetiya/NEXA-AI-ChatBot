import React, { useState } from 'react';

export default function Modals({
    mysqlOpen,
    onCloseMysql,
    onConnectMysql,
    mongoOpen,
    onCloseMongo,
    onConnectMongo
}) {
    // MySQL state
    const [mysqlHost, setMysqlHost] = useState('localhost');
    const [mysqlPort, setMysqlPort] = useState(3306);
    const [mysqlUser, setMysqlUser] = useState('root');
    const [mysqlPassword, setMysqlPassword] = useState('');
    const [mysqlDatabase, setMysqlDatabase] = useState('');

    // MongoDB state
    const [mongoUri, setMongoUri] = useState('mongodb://localhost:27017/');
    const [mongoDatabase, setMongoDatabase] = useState('');
    const [mongoCollection, setMongoCollection] = useState('');

    return (
        <>
            {/* MySQL Modal */}
            <div className={`modal-overlay ${mysqlOpen ? 'show' : ''}`} id="mysql-modal">
                <div className="modal">
                    <h3>🐬 Connect MySQL Database</h3>
                    <label>Host</label>
                    <input type="text" value={mysqlHost} onChange={e => setMysqlHost(e.target.value)} />
                    <label>Port</label>
                    <input type="number" value={mysqlPort} onChange={e => setMysqlPort(parseInt(e.target.value))} />
                    <label>Username</label>
                    <input type="text" value={mysqlUser} onChange={e => setMysqlUser(e.target.value)} />
                    <label>Password</label>
                    <input type="password" value={mysqlPassword} onChange={e => setMysqlPassword(e.target.value)} />
                    <label>Database Name</label>
                    <input type="text" placeholder="e.g. my_app_db" value={mysqlDatabase} onChange={e => setMysqlDatabase(e.target.value)} />
                    <div className="modal-actions">
                        <button className="modal-btn cancel" onClick={onCloseMysql}>Cancel</button>
                        <button className="modal-btn connect" onClick={() => onConnectMysql({
                            host: mysqlHost, port: mysqlPort, username: mysqlUser, password: mysqlPassword, database: mysqlDatabase
                        })}>Connect</button>
                    </div>
                </div>
            </div>

            {/* MongoDB Modal */}
            <div className={`modal-overlay ${mongoOpen ? 'show' : ''}`} id="mongodb-modal">
                <div className="modal">
                    <h3>🍃 Connect MongoDB Database</h3>
                    <label>Connection URI</label>
                    <input type="text" value={mongoUri} onChange={e => setMongoUri(e.target.value)} />
                    <label>Database Name</label>
                    <input type="text" placeholder="e.g. my_mongo_db" value={mongoDatabase} onChange={e => setMongoDatabase(e.target.value)} />
                    <label>Collection Name (optional)</label>
                    <input type="text" placeholder="e.g. users" value={mongoCollection} onChange={e => setMongoCollection(e.target.value)} />
                    <div className="modal-actions">
                        <button className="modal-btn cancel" onClick={onCloseMongo}>Cancel</button>
                        <button className="modal-btn connect" onClick={() => onConnectMongo({
                            uri: mongoUri, database: mongoDatabase, collection: mongoCollection
                        })}>Connect</button>
                    </div>
                </div>
            </div>
        </>
    );
}
