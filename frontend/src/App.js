import React, { useEffect, useMemo, useState, useCallback, createContext, useContext } from "react";
import "@/App.css";
import { BrowserRouter, Routes, Route, useNavigate, Navigate } from "react-router-dom";
import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Axios instance
const api = axios.create({ baseURL: API });

// Auth Context
const AuthContext = createContext(null);
const useAuth = () => useContext(AuthContext);

function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem("token") || "");
  const [role, setRole] = useState(() => localStorage.getItem("role") || "");
  const [username, setUsername] = useState(() => localStorage.getItem("username") || "");

  useEffect(() => {
    if (token) api.defaults.headers.common["Authorization"] = `Bearer ${token}`;
    else delete api.defaults.headers.common["Authorization"];
  }, [token]);

  const login = async (username, password) => {
    const res = await api.post("/auth/login", { username, password });
    const { access_token, role, username: uname } = res.data;
    setToken(access_token);
    setRole(role);
    setUsername(uname);
    localStorage.setItem("token", access_token);
    localStorage.setItem("role", role);
    localStorage.setItem("username", uname);
    return role;
  };

  const logout = () => {
    setToken("");
    setRole("");
    setUsername("");
    localStorage.removeItem("token");
    localStorage.removeItem("role");
    localStorage.removeItem("username");
  };

  const value = useMemo(() => ({ token, role, username, login, logout }), [token, role, username]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

// UI Components
function Page({ children }) {
  return (
    <div className="min-h-screen bg-neutral-950 text-white">
      <div className="max-w-6xl mx-auto px-4 py-8">{children}</div>
    </div>
  );
}

function Card({ title, children, actions }) {
  return (
    <div className="bg-neutral-900/60 border border-neutral-800 rounded-2xl p-6 shadow-xl">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-xl font-semibold">{title}</h2>
        {actions}
      </div>
      {children}
    </div>
  );
}

function Button({ className = "", ...props }) {
  return (
    <button
      className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 bg-emerald-500 hover:bg-emerald-400 text-black font-semibold transition ${className}`}
      {...props}
    />
  );
}

function Input({ label, ...props }) {
  return (
    <label className="block">
      <span className="text-sm text-neutral-300">{label}</span>
      <input
        className="mt-1 w-full rounded-lg bg-neutral-800 border border-neutral-700 px-3 py-2 focus:outline-none focus:ring-2 focus:ring-emerald-500"
        {...props}
      />
    </label>
  );
}

// Pages
function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const onSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const role = await login(username, password);
      if (role === "doctor") navigate("/doctor");
      else navigate("/reception");
    } catch (err) {
      setError("Invalid credentials");
    } finally {
      setLoading(false);
    }
  };

  return (
    <Page>
      <div className="max-w-md mx-auto mt-24">
        <Card title="Clinic Login">
          <form onSubmit={onSubmit} className="space-y-4">
            <Input label="Username" value={username} onChange={(e) => setUsername(e.target.value)} placeholder="dr_smith or reception_one" />
            <Input label="Password" value={password} type="password" onChange={(e) => setPassword(e.target.value)} placeholder="doctor123 or recept123" />
            {error && <p className="text-red-400 text-sm">{error}</p>}
            <Button type="submit" disabled={loading} className="w-full justify-center">
              {loading ? "Signing in..." : "Sign In"}
            </Button>
          </form>
          <p className="text-xs text-neutral-400 mt-4">Demo creds: dr_smith/doctor123, reception_one/recept123</p>
        </Card>
      </div>
    </Page>
  );
}

function TopBar() {
  const { role, username, logout } = useAuth();
  return (
    <div className="flex items-center justify-between mb-6">
      <div>
        <h1 className="text-2xl font-bold">HealthQueue</h1>
        <p className="text-neutral-400 text-sm">Role: {role} • {username}</p>
      </div>
      <Button className="bg-neutral-200 hover:bg-white" onClick={logout}>Logout</Button>
    </div>
  );
}

function ReceptionistDashboard() {
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [reason, setReason] = useState("");
  const [queued, setQueued] = useState([]);
  const [createdToken, setCreatedToken] = useState(null);

  const refreshQueue = useCallback(async () => {
    const res = await api.get("/queue/list");
    setQueued(res.data);
  }, []);

  useEffect(() => {
    refreshQueue();
    const id = setInterval(refreshQueue, 2000);
    return () => clearInterval(id);
  }, [refreshQueue]);

  const addPatient = async (e) => {
    e.preventDefault();
    const res = await api.post("/queue/new", { name, phone, reason });
    setCreatedToken(res.data.token_number);
    setName("");
    setPhone("");
    setReason("");
    refreshQueue();
  };

  return (
    <Page>
      <TopBar />
      <div className="grid md:grid-cols-2 gap-6">
        <Card title="New Patient">
          <form className="space-y-4" onSubmit={addPatient}>
            <Input label="Full name" value={name} onChange={(e) => setName(e.target.value)} required />
            <Input label="Phone" value={phone} onChange={(e) => setPhone(e.target.value)} />
            <Input label="Reason" value={reason} onChange={(e) => setReason(e.target.value)} />
            <Button type="submit">Create Token</Button>
            {createdToken && <p className="text-emerald-400 text-sm">Token #{createdToken} created</p>}
          </form>
        </Card>
        <Card title="Waiting Queue">
          <div className="space-y-3 max-h-[420px] overflow-auto pr-2">
            {queued.length === 0 && <p className="text-neutral-400">No patients in queue.</p>}
            {queued.map((q) => (
              <div key={q.id} className="flex items-center justify-between bg-neutral-800 rounded-lg px-4 py-3">
                <div>
                  <p className="font-semibold">Token #{q.token_number} • {q.patient?.name}</p>
                  <p className="text-neutral-400 text-xs">Reason: {q.patient?.reason || "-"}</p>
                </div>
                <span className="text-xs px-2 py-1 rounded bg-amber-500/20 text-amber-300">{q.status}</span>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </Page>
  );
}

function DoctorDashboard() {
  const [current, setCurrent] = useState(null);

  const refreshCurrent = useCallback(async () => {
    const res = await api.get("/queue/current");
    setCurrent(res.data);
  }, []);

  useEffect(() => {
    refreshCurrent();
    const id = setInterval(refreshCurrent, 2000);
    return () => clearInterval(id);
  }, [refreshCurrent]);

  const callNext = async () => {
    await api.post("/queue/next");
    refreshCurrent();
  };

  const complete = async () => {
    if (!current) return;
    await api.post("/queue/complete", { queue_id: current.id });
    refreshCurrent();
  };

  return (
    <Page>
      <TopBar />
      <div className="grid md:grid-cols-2 gap-6 items-start">
        <Card title="Now Serving" actions={<Button onClick={callNext}>Call Next</Button>}>
          {current ? (
            <div className="text-center py-6">
              <div className="text-6xl font-black tracking-tight">#{current.token_number}</div>
              <div className="mt-2 text-neutral-300 text-lg">{current.patient?.name}</div>
              <div className="mt-6">
                <Button onClick={complete} className="bg-sky-400 hover:bg-sky-300">Complete</Button>
              </div>
            </div>
          ) : (
            <p className="text-neutral-400">No patient is currently called.</p>
          )}
        </Card>
        <Card title="Details">
          {current ? (
            <div className="space-y-2">
              <p><span className="text-neutral-400">Reason:</span> {current.patient?.reason || '-'}</p>
              <p><span className="text-neutral-400">Phone:</span> {current.patient?.phone || '-'}</p>
              <p><span className="text-neutral-400">Status:</span> {current.status}</p>
            </div>
          ) : (
            <p className="text-neutral-400">Call next to see patient details.</p>
          )}
        </Card>
      </div>
    </Page>
  );
}

function ProtectedRoute({ role: requiredRole, children }) {
  const { role } = useAuth();
  if (!role) return <Navigate to="/login" replace />;
  if (requiredRole && role !== requiredRole) return <Navigate to="/login" replace />;
  return children;
}

function AppRoutes() {
  const { role } = useAuth();
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/reception" element={<ProtectedRoute role="receptionist"><ReceptionistDashboard /></ProtectedRoute>} />
      <Route path="/doctor" element={<ProtectedRoute role="doctor"><DoctorDashboard /></ProtectedRoute>} />
      <Route path="/" element={<Navigate to={role === "doctor" ? "/doctor" : role === "receptionist" ? "/reception" : "/login"} replace />} />
    </Routes>
  );
}

function App() {
  return (
    <div className="App">
      <BrowserRouter>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </BrowserRouter>
    </div>
  );
}

export default App;
