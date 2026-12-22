"use client";

import React, { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import Header from "../components/ui/header";
import Footer from "../components/ui/footer";
import { getAuthToken } from "../utils/handleToken";
import { Loader2, Pencil, Plus, BarChart2, Users, Calendar, Edit3, Clipboard } from "lucide-react";
import { toast} from 'react-toastify';


export default function OrgDashboard() {
  const [orgData, setOrgData] = useState(null);
  const [formData, setFormData] = useState({});
  const [loading, setLoading] = useState(true);
  const [visible, setVisible] = useState(false);
  const [editingField, setEditingField] = useState(null);
  const [viewerType, setViewerType] = useState("guest");
  const [interviews, setInterviews] = useState([]);

  const navigate = useNavigate();
  const { id } = useParams();
  const API_URL = import.meta.env.VITE_API_URL;

  useEffect(() => {
    const token = getAuthToken();
    fetch(`${API_URL}/organization/org/${id}/`)
      .then((res) => {
        if (!res.ok) throw new Error("Failed to fetch organization data");
        return res.json();
      })
      .then((data) => {
        setOrgData(data);
        setFormData(data);
        setTimeout(() => setVisible(true), 200);
      })
      .catch(() => toast.error("Could not load organization details."))
      .finally(() => setLoading(false));

    if (token) {
      fetch(`${API_URL}/organization/check-org/${id}/`, {
        headers: { Authorization: `Token ${token}` },
      })
        .then((res) => {
          if (!res.ok) throw new Error();
          return res.json();
        })
        .then((data) => {
          if (data.is_organization) {
            setViewerType("owner");
            fetch(`${API_URL}/interview/get-interviews/`, {
              headers: { Authorization: `Token ${token}` },
            })
              .then((res) => {
                if (!res.ok) throw new Error("Failed to fetch interviews");
                return res.json();
              })
              .then((data) => {
                // Add `hasApplications` flag for each interview
                const fetchApplications = async () => {
                  const updated = await Promise.all(
                    data.map(async (interview) => {
                      try {
                        const res = await fetch(
                          `${API_URL}/interview/get-applications/${interview.id}/`,
                          { headers: { Authorization: `Token ${token}` } }
                        );
                        if (res.ok) {
                          const apps = await res.json();
                          return { ...interview, hasApplications: apps.length > 0 };
                        }
                      } catch (err) {
                        console.error("Error checking applications", err);
                      }
                      return { ...interview, hasApplications: false };
                    })
                  );
                  setInterviews(updated);
                };
                fetchApplications();
              })
              .catch(() => toast.error("Could not load interviews."));
          } else {
            setViewerType("guest");
          }
        })
        .catch(() => setViewerType("guest"));
    }
  }, [id]);

  const handleChange = (e) => {
    setFormData((prev) => ({ ...prev, [e.target.name]: e.target.value }));
  };

  const handleSave = async (field) => {
    const token = getAuthToken();
    if (viewerType !== "owner") return;

    try {
      const res = await fetch(`${API_URL}/organization/update/`, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Token ${token}`,
        },
        body: JSON.stringify({ [field]: formData[field] }),
      });

      const data = await res.json();
      if (res.ok) {
        setOrgData((prev) => ({ ...prev, [field]: formData[field] }));
        setEditingField(null);
      } else {
        toast.error("Update failed: " + JSON.stringify(data));
      }
    } catch {
      toast.error("Server error while updating.");
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center text-white bg-slate-900">
        <Loader2 className="w-6 h-6 mr-2 animate-spin" /> Loading organization data...
      </div>
    );
  }

  if (!orgData) {
    return (
      <div className="min-h-screen flex items-center justify-center text-red-300 bg-slate-900">
        Organization not found.
      </div>
    );
  }

  const { email, orgname, address, photo, Description } = orgData;

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900 text-white relative overflow-hidden">
      <Header viewerType={viewerType} />

      <div className="flex flex-col items-center justify-center py-16 px-4 relative z-10">
        <div className={`max-w-5xl w-full transform transition-all duration-1000 ${visible ? "translate-y-0 opacity-100" : "translate-y-10 opacity-0"}`}>
          <div className="bg-slate-800/40 backdrop-blur-xl p-8 rounded-2xl shadow-2xl border border-slate-700/50 relative overflow-hidden">
            <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-transparent via-purple-400/50 to-transparent animate-shimmer"></div>

            <div className="flex flex-col items-center space-y-6">
              {viewerType === "owner" && editingField === "photo" ? (
                <div className="flex flex-col items-center">
                  <input type="text" name="photo" value={formData.photo} onChange={handleChange} className="bg-slate-700 text-white p-2 rounded mb-2" />
                  <button onClick={() => handleSave("photo")} className="text-sm bg-purple-600 px-3 py-1 rounded">Save</button>
                </div>
              ) : (
                <img src={photo} alt="Organization Logo" className={`w-28 h-28 rounded-full border-2 border-purple-500 shadow-lg ${viewerType === "owner" ? "cursor-pointer" : ""}`} onClick={() => viewerType === "owner" && setEditingField("photo")} />
              )}

              <h1 className="text-3xl font-bold flex items-center gap-2">
                {viewerType === "owner" && editingField === "orgname" ? (
                  <>
                    <input type="text" name="orgname" value={formData.orgname} onChange={handleChange} className="bg-slate-700 text-white p-2 rounded" />
                    <button onClick={() => handleSave("orgname")} className="text-sm bg-purple-600 px-3 py-1 rounded">Save</button>
                  </>
                ) : (
                  <>
                    {orgname}
                    {viewerType === "owner" && <Pencil className="w-4 h-4 cursor-pointer" onClick={() => setEditingField("orgname")} />}
                  </>
                )}
              </h1>

              <div className="text-center space-y-2">
                <p className="text-sm text-slate-400 flex items-center gap-2">
                  <span className="text-purple-300 font-semibold">Email:</span> {email}
                </p>
                <p className="text-sm text-slate-400 flex items-center gap-2">
                  <span className="text-purple-300 font-semibold">Address:</span>
                  {viewerType === "owner" && editingField === "address" ? (
                    <>
                      <input type="text" name="address" value={formData.address} onChange={handleChange} className="bg-slate-700 text-white p-1 rounded ml-2" />
                      <button onClick={() => handleSave("address")} className="text-xs bg-purple-600 px-2 py-1 rounded ml-2">Save</button>
                    </>
                  ) : (
                    <>
                      <span>{address}</span>
                      {viewerType === "owner" && <Pencil className="w-4 h-4 cursor-pointer" onClick={() => setEditingField("address")} />}
                    </>
                  )}
                </p>

                <p className="text-sm text-slate-400 flex items-start gap-2">
                  <span className="text-purple-300 font-semibold">Description:</span>
                  {viewerType === "owner" && editingField === "Description" ? (
                    <div className="flex flex-col w-full">
                      <textarea name="Description" value={formData.Description} onChange={handleChange} rows={3} className="bg-slate-700 text-white p-2 rounded w-full mt-1" />
                      <button onClick={() => handleSave("Description")} className="text-sm bg-purple-600 px-3 py-1 rounded mt-2 self-end">Save</button>
                    </div>
                  ) : (
                    <span className="flex-1">
                      {Description || "No description provided."}
                      {viewerType === "owner" && <Pencil className="w-4 h-4 cursor-pointer ml-2" onClick={() => setEditingField("Description")} />}
                    </span>
                  )}
                </p>
              </div>
            </div>
          </div>

          {viewerType === "owner" && (
            <div className="mt-8 flex justify-end">
              <button
                onClick={() => navigate('/interview')}
                className="flex items-center gap-2 bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700 px-6 py-3 rounded-xl font-semibold transition-all duration-200 shadow-lg hover:shadow-xl transform hover:scale-105"
              >
                <Plus className="w-5 h-5" />
                Create New Interview
              </button>
            </div>
          )}

          {viewerType === "owner" && interviews.length > 0 && (
            <div className="mt-8">
              {/* Stats Bar */}
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-8">
                <div className="bg-purple-600/20 border border-purple-500/20 rounded-xl p-4 flex items-center gap-3">
                  <Clipboard className="w-8 h-8 text-purple-400" />
                  <div>
                    <p className="text-2xl font-bold text-white">{interviews.length}</p>
                    <p className="text-xs text-slate-400">Total Interviews</p>
                  </div>
                </div>
                <div className="bg-blue-600/20 border border-blue-500/20 rounded-xl p-4 flex items-center gap-3">
                  <Users className="w-8 h-8 text-blue-400" />
                  <div>
                    <p className="text-2xl font-bold text-white">
                      {interviews.filter(i => i.hasApplications).length}
                    </p>
                    <p className="text-xs text-slate-400">With Applicants</p>
                  </div>
                </div>
                <div className="bg-emerald-600/20 border border-emerald-500/20 rounded-xl p-4 flex items-center gap-3">
                  <BarChart2 className="w-8 h-8 text-emerald-400" />
                  <div>
                    <p className="text-2xl font-bold text-white">
                      {Math.round(interviews.reduce((sum, i) => sum + (i.DSA || 0), 0) / Math.max(interviews.length, 1))}%
                    </p>
                    <p className="text-xs text-slate-400">Avg DSA Weight</p>
                  </div>
                </div>
              </div>

              <h2 className="text-2xl font-semibold mb-4 text-purple-300">Your Interviews</h2>
              <div className="grid md:grid-cols-2 gap-6">
                {interviews.map((interview) => (
                  <div
                    key={interview.id}
                    className="bg-slate-800/40 p-6 rounded-xl border border-slate-700/50 shadow-md space-y-3 hover:border-purple-500/40 transition-all duration-300 hover:shadow-purple-500/10 hover:shadow-xl"
                  >
                    <div className="flex items-start justify-between">
                      <div>
                        <h3 className="text-white font-bold text-lg">{interview.post}</h3>
                        <p className="text-slate-400 text-sm mt-1 line-clamp-2">{interview.desc}</p>
                      </div>
                      <span className="text-xs bg-purple-600/20 text-purple-300 border border-purple-500/20 px-2 py-1 rounded-full whitespace-nowrap ml-2">
                        {interview.experience}y exp
                      </span>
                    </div>

                    <div className="grid grid-cols-2 gap-2 text-sm">
                      <div className="bg-slate-700/30 rounded-lg p-2">
                        <p className="text-purple-400 text-xs font-medium">DSA</p>
                        <p className="text-white font-semibold">{interview.DSA}%</p>
                      </div>
                      <div className="bg-slate-700/30 rounded-lg p-2">
                        <p className="text-blue-400 text-xs font-medium">Dev</p>
                        <p className="text-white font-semibold">{interview.Dev}%</p>
                      </div>
                    </div>

                    <div className="flex items-center gap-2 text-xs text-slate-400">
                      <Calendar className="w-3 h-3" />
                      <span>Deadline: {new Date(interview.submissionDeadline).toLocaleDateString()}</span>
                    </div>

                    <div className="flex flex-wrap gap-2 pt-1">
                      <button
                        onClick={() => navigate(`/interview/${interview.id}`)}
                        className="flex items-center gap-1.5 bg-purple-600 hover:bg-purple-700 px-3 py-1.5 rounded-lg text-sm font-medium transition-colors"
                      >
                        <Edit3 className="w-3 h-3" /> Edit
                      </button>
                      {interview.hasApplications && (
                        <button
                          onClick={() => navigate(`/applications/${interview.id}`)}
                          className="flex items-center gap-1.5 bg-blue-600 hover:bg-blue-700 px-3 py-1.5 rounded-lg text-sm font-medium transition-colors"
                        >
                          <Users className="w-3 h-3" /> Applications
                        </button>
                      )}
                      <button
                        onClick={() => navigate(`/leaderboard/${interview.id}`)}
                        className="flex items-center gap-1.5 bg-emerald-700 hover:bg-emerald-800 px-3 py-1.5 rounded-lg text-sm font-medium transition-colors"
                      >
                        <BarChart2 className="w-3 h-3" /> Leaderboard
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>

      <Footer />

    </div>
  );
}
