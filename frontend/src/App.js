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

function PatientProfiles() {
  const [q, setQ] = useState("");
  const [loading, setLoading] = useState(false);
  const [patients, setPatients] = useState([]);
  const [selected, setSelected] = useState(null);
  const [history, setHistory] = useState([]);

  const search = async (e) => {
    e?.preventDefault?.();
    setLoading(true);
    try {
      const res = await api.get("/patients", { params: q ? { q } : {} });
      setPatients(res.data);
    } finally {
      setLoading(false);
    }
  };

  const viewHistory = async (p) => {
    setSelected(p);
    const res = await api.get(`/patients/${p.id}/history`);
    setHistory(res.data);
  };

  useEffect(() => {
    search();
  }, []);

  return (
    <Card title="Patient Profiles">
      <form onSubmit={search} className="flex gap-3 mb-4">
        <input className="flex-1 rounded-lg bg-neutral-800 border border-neutral-700 px-3 py-2" placeholder="Search by name or phone" value={q} onChange={(e) => setQ(e.target.value)} />
        <Button type="submit">Search</Button>
      </form>
      {loading && <p className="text-neutral-400 text-sm">Searching...</p>}
      <div className="space-y-2 max-h-[300px] overflow-auto pr-2">
        {patients.length === 0 && <p className="text-neutral-500 text-sm">No patients found.</p>}
        {patients.map((p) => (
          <div key={p.id} className="bg-neutral-800 rounded-lg px-3 py-2 flex items-center justify-between">
            <div>
              <div className="font-medium">{p.name}</div>
              <div className="text-neutral-400 text-xs">{p.phone || '-'}{p.notes ? ` • ${p.notes}` : ''}</div>
            </div>
            <Button className="bg-neutral-300 hover:bg-white" onClick={() => viewHistory(p)}>History</Button>
          </div>
        ))}
      </div>
      {selected && (
        <div className="mt-4">
          <h3 className="text-sm text-neutral-400 mb-2">Visit History for {selected.name}</h3>
          <div className="space-y-2 max-h-[240px] overflow-auto pr-2">
            {history.length === 0 && <p className="text-neutral-500 text-sm">No visits yet.</p>}
            {history.map((h) => (
              <div key={h.id} className="bg-neutral-800 rounded-lg px-3 py-2 flex items-center justify-between">
                <div>
                  <div className="font-medium">Token #{h.token_number} • {h.patient?.reason || '-'}</div>
                  <div className="text-neutral-400 text-xs">Status: {h.status} • At: {new Date(h.created_at).toLocaleString()}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </Card>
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
        <div className="md:col-span-2">
          <PatientProfiles />
        </div>
      </div>
    </Page>
  );
}

function DoctorDashboard() {
  const [current, setCurrent] = useState(null);
  const [bill, setBill] = useState(null);
  const [desc, setDesc] = useState("");
  const [amount, setAmount] = useState("");
  const [qty, setQty] = useState(1);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const refreshCurrent = useCallback(async () => {
    const res = await api.get("/queue/current");
    setCurrent(res.data);
  }, []);

  const refreshBill = useCallback(async (qid) => {
    if (!qid) return setBill(null);
    const res = await api.get(`/billing/by-queue/${qid}`);
    setBill(res.data);
  }, []);

  useEffect(() => {
    refreshCurrent();
    const id = setInterval(refreshCurrent, 2000);
    return () => clearInterval(id);
  }, [refreshCurrent]);

  useEffect(() => {
    refreshBill(current?.id);
  }, [current, refreshBill]);

  const callNext = async () => {
    await api.post("/queue/next");
    await refreshCurrent();
  };

  const complete = async () => {
    if (!current) return;
    await api.post("/queue/complete", { queue_id: current.id });
    await refreshCurrent();
  };

  const addItem = async (e) => {
    e.preventDefault();
    if (!current) return;
    setSaving(true);
    setError("");
    try {
      const payload = { queue_id: current.id, description: desc, amount: parseFloat(amount || 0), quantity: parseInt(qty || 1) };
      const res = await api.post("/billing/add-item", payload);
      setBill(res.data);
      setDesc("");
      setAmount("");
      setQty(1);
    } catch (err) {
      setError("Unable to add item");
    } finally {
      setSaving(false);
    }
  };

  const finalize = async () => {
    if (!current) return;
    const res = await api.post("/billing/finalize", { queue_id: current.id });
    setBill(res.data);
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
              <div className="mt-6 flex items-center justify-center gap-3">
                <Button onClick={complete} className="bg-sky-400 hover:bg-sky-300">Complete</Button>
              </div>
            </div>
          ) : (
            <p className="text-neutral-400">No patient is currently called.</p>
          )}
        </Card>
        <Card title="Billing" actions={bill?.status === 'finalized' ? <span className="text-emerald-400 text-sm">Finalized</span> : null}>
          {current ? (
            <div className="space-y-4">
              <div>
                <h3 className="text-sm text-neutral-400 mb-2">Line Items</h3>
                <div className="space-y-2">
                  {(bill?.items || []).length === 0 && <p className="text-neutral-500 text-sm">No items yet.</p>}
                  {(bill?.items || []).map((it) => (
                    <div key={it.id} className="flex items-center justify-between bg-neutral-800 rounded-lg px-3 py-2">
                      <div>
                        <p className="font-medium">{it.description}</p>
                        <p className="text-neutral-400 text-xs">Qty {it.quantity}</p>
                      </div>
                      <div className="font-semibold">${Number(it.line_total || it.amount * it.quantity).toFixed(2)}</div>
                    </div>
                  ))}
                </div>
              </div>

              <form className="grid grid-cols-6 gap-3" onSubmit={addItem}>
                <input className="col-span-3 rounded-lg bg-neutral-800 border border-neutral-700 px-3 py-2" placeholder="Service" value={desc} onChange={(e) => setDesc(e.target.value)} required disabled={bill?.status === 'finalized'} />
                <input className="col-span-2 rounded-lg bg-neutral-800 border border-neutral-700 px-3 py-2" placeholder="Amount" type="number" min="0" step="0.01" value={amount} onChange={(e) => setAmount(e.target.value)} required disabled={bill?.status === 'finalized'} />
                <input className="col-span-1 rounded-lg bg-neutral-800 border border-neutral-700 px-3 py-2" placeholder="Qty" type="number" min="1" value={qty} onChange={(e) => setQty(e.target.value)} required disabled={bill?.status === 'finalized'} />
                <div className="col-span-6">
                  <Button type="submit" disabled={saving || bill?.status === 'finalized'}>Add Item</Button>
                  {error && <span className="text-red-400 text-sm ml-3">{error}</span>}
                </div>
              </form>

              <div className="flex items-center justify-between pt-2 border-t border-neutral-800">
                <div className="text-neutral-400">Subtotal</div>
                <div className="font-semibold">${Number(bill?.subtotal || 0).toFixed(2)}</div>
              </div>
              <div className="flex items-center justify-between">
                <div className="text-neutral-400">Tax</div>
                <div className="font-semibold">${Number(bill?.tax || 0).toFixed(2)}</div>
              </div>
              <div className="flex items-center justify-between text-lg">
                <div className="">Total</div>
                <div className="font-bold">${Number(bill?.total || 0).toFixed(2)}</div>
              </div>
              <div>
                <Button onClick={finalize} className="bg-amber-400 hover:bg-amber-300" disabled={bill?.status === 'finalized'}>Finalize Bill</Button>
              </div>
            </div>
          ) : (
            <p className="text-neutral-400">Call next to start billing.</p>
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
