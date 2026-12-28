import { useCallback, useEffect, useState } from "react";
import axios from "axios";
import "./App.css";
const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";
axios.interceptors.request.use((config) => {
    const token = localStorage.getItem("researchiq_token");
    if (token) {
        config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
});
axios.interceptors.response.use((response) => response, (error) => {
    const isLogin = error.config?.url?.endsWith("/auth/login");
    if (error.response?.status === 401 && !isLogin) {
        window.dispatchEvent(new Event("researchiq:session-expired"));
    }
    return Promise.reject(error);
});
// FastAPI sends validation errors as a list of objects, which React cannot render.
function errorText(error, fallback) {
    if (!error.response) {
        return "Could not reach the server. Check your connection and try again.";
    }
    const detail = error.response.data?.detail;
    if (typeof detail === "string") {
        return detail;
    }
    return (Array.isArray(detail) && detail[0]?.msg) || fallback;
}
function SidebarButton({ page, icon, activePage, onNavigate, children }) {
    return (<button className={`nav-item ${activePage === page ? "active" : ""}`} type="button" onClick={() => onNavigate(page)}>
      <span className="nav-icon">{icon}</span>
      <span>{children}</span>
    </button>);
}
function App() {
    const [authMode, setAuthMode] = useState("login");
    const [authName, setAuthName] = useState("");
    const [authEmail, setAuthEmail] = useState("");
    const [authPassword, setAuthPassword] = useState("");
    const [authLoading, setAuthLoading] = useState(false);
    const [authMessage, setAuthMessage] = useState("");
    const [token, setToken] = useState(() => localStorage.getItem("researchiq_token"));
    const [currentUser, setCurrentUser] = useState(() => {
        try {
            const savedUser = localStorage.getItem("researchiq_user");
            return savedUser ? JSON.parse(savedUser) : null;
        }
        catch {
            return null;
        }
    });
    const [activePage, setActivePage] = useState("dashboard");
    const [viewerPaper, setViewerPaper] = useState(null);
    const [viewerUrl, setViewerUrl] = useState(null);
    const [viewerLoading, setViewerLoading] = useState(false);
    const [viewerError, setViewerError] = useState("");
    const [collections, setCollections] = useState([]);
    const [collectionNotice, setCollectionNotice] = useState("");
    const [name, setName] = useState("");
    const [description, setDescription] = useState("");
    const [selectedCollection, setSelectedCollection] = useState(null);
    const [papers, setPapers] = useState([]);
    async function updatePaperFlag(paper, key) {
        setFlagSavingId(paper.id);
        try {
            const response = await axios.patch(`${API}/papers/${paper.id}/flags`, {
                [key]: !paper[key],
            });
            setSavedPapers((current) => current.map((item) => item.id === paper.id ? response.data : item));
        }
        catch (error) {
            setAnalysisNotice(errorText(error, "Could not update paper. Try again."));
        }
        finally {
            setFlagSavingId(null);
        }
    }
    const [uploadPaperId, setUploadPaperId] = useState("");
    const [uploadFile, setUploadFile] = useState(null);
    const [uploading, setUploading] = useState(false);
    const [uploadMessage, setUploadMessage] = useState("");
    const [searchQuery, setSearchQuery] = useState("");
    const [searchResults, setSearchResults] = useState([]);
    const [searching, setSearching] = useState(false);
    const [searchMessage, setSearchMessage] = useState("");
    const [collectionChoices, setCollectionChoices] = useState({});
    const [semanticPaperId, setSemanticPaperId] = useState("");
    const [semanticQuery, setSemanticQuery] = useState("");
    const [semanticResults, setSemanticResults] = useState([]);
    const [semanticSearching, setSemanticSearching] = useState(false);
    const [semanticMessage, setSemanticMessage] = useState("");
    const [aiMode, setAiMode] = useState("qa");
    const [aiPaperId, setAiPaperId] = useState("");
    const [aiQuestion, setAiQuestion] = useState("");
    const [aiAnswer, setAiAnswer] = useState(null);
    const [aiLoading, setAiLoading] = useState(false);
    const [aiMessage, setAiMessage] = useState("");
    const [summaryPaperId, setSummaryPaperId] = useState("");
    const [summaryResult, setSummaryResult] = useState(null);
    const [comparePaperA, setComparePaperA] = useState("");
    const [comparePaperB, setComparePaperB] = useState("");
    const [compareResult, setCompareResult] = useState(null);
    const [savedPapers, setSavedPapers] = useState([]);
    const [paperFilter, setPaperFilter] = useState("all");
    const [tags, setTags] = useState([]);
    const [paperTags, setPaperTags] = useState({});
    const [newTagName, setNewTagName] = useState("");
    const [selectedTagByPaper, setSelectedTagByPaper] = useState({});
    const [tagFilter, setTagFilter] = useState("all");
    const [tagBusy, setTagBusy] = useState(false);
    const [tagNotice, setTagNotice] = useState("");
    const [flagSavingId, setFlagSavingId] = useState(null);
    const [deletingPaperId, setDeletingPaperId] = useState(null);
    const [analyzingPaperId, setAnalyzingPaperId] = useState(null);
    const [analyzingSearchIndex, setAnalyzingSearchIndex] = useState(null);
    const [analysisNotice, setAnalysisNotice] = useState("");
    const handleAuthSubmit = async (e) => {
        e.preventDefault();
        setAuthMessage("");
        if (!authEmail.trim() || !authPassword) {
            setAuthMessage("Please enter your email and password.");
            return;
        }
        if (authMode === "register" && !authName.trim()) {
            setAuthMessage("Please enter your name.");
            return;
        }
        try {
            setAuthLoading(true);
            if (authMode === "register") {
                await axios.post(`${API}/auth/register`, {
                    name: authName.trim(),
                    email: authEmail.trim(),
                    password: authPassword,
                });
                setAuthMode("login");
                setAuthPassword("");
                setAuthMessage("Account created successfully. Please sign in.");
                return;
            }
            const response = await axios.post(`${API}/auth/login`, {
                email: authEmail.trim(),
                password: authPassword,
            });
            const accessToken = response.data.access_token;
            const user = response.data.user;
            localStorage.setItem("researchiq_token", accessToken);
            localStorage.setItem("researchiq_user", JSON.stringify(user));
            setToken(accessToken);
            setCurrentUser(user);
            setAuthPassword("");
            setActivePage("dashboard");
        }
        catch (error) {
            setAuthMessage(errorText(error, authMode === "login"
                ? "Login failed. Please check your email and password."
                : "Registration failed. Please try again."));
        }
        finally {
            setAuthLoading(false);
        }
    };
    const openPDFViewer = async (paper) => {
        setViewerPaper(paper);
        setViewerUrl(null);
        setViewerError("");
        setViewerLoading(true);
        try {
            const response = await axios.get(`${API}/papers/${paper.id}/pdf`, {
                responseType: "blob",
            });
            const pdfBlob = new Blob([response.data], { type: "application/pdf" });
            const url = URL.createObjectURL(pdfBlob);
            setViewerUrl(url);
        }
        catch (error) {
            setViewerError(errorText(error, "Could not load this PDF."));
        }
        finally {
            setViewerLoading(false);
        }
    };
    const closePDFViewer = () => {
        setViewerPaper(null);
        setViewerUrl(null);
        setViewerError("");
    };
    useEffect(() => {
        return () => {
            if (viewerUrl)
                URL.revokeObjectURL(viewerUrl);
        };
    }, [viewerUrl]);
    const logout = useCallback(() => {
        localStorage.removeItem("researchiq_token");
        localStorage.removeItem("researchiq_user");
        setToken(null);
        setCurrentUser(null);
        setAuthPassword("");
        setAuthMessage("");
        setActivePage("dashboard");
        setCollections([]);
        setSavedPapers([]);
        setPapers([]);
        setSelectedCollection(null);
        setSearchResults([]);
        setSemanticResults([]);
        setAiAnswer(null);
        setSummaryResult(null);
        setCompareResult(null);
        setAnalysisNotice("");
        setTags([]);
        setPaperTags({});
        setTagFilter("all");
        setTagNotice("");
        setPaperFilter("all");
        setCollectionNotice("");
        setViewerPaper(null);
        setViewerUrl(null);
        setSearchQuery("");
        setSearchMessage("");
        setCollectionChoices({});
        setSemanticPaperId("");
        setSemanticQuery("");
        setSemanticMessage("");
        setUploadPaperId("");
        setUploadFile(null);
        setUploadMessage("");
        setAiPaperId("");
        setAiQuestion("");
        setAiMessage("");
        setSummaryPaperId("");
        setComparePaperA("");
        setComparePaperB("");
    }, []);
    useEffect(() => {
        const handleExpired = () => {
            logout();
            setAuthMode("login");
            setAuthMessage("Your session has expired. Please sign in again.");
        };
        window.addEventListener("researchiq:session-expired", handleExpired);
        return () => window.removeEventListener("researchiq:session-expired", handleExpired);
    }, [logout]);
    const loadCollections = useCallback(async () => {
        try {
            const response = await axios.get(`${API}/collections`);
            setCollections(response.data);
        }
        catch (error) {
            console.error("Error loading collections:", error);
        }
    }, []);
    const loadPaperTags = useCallback(async (paperList) => {
        const results = await Promise.allSettled(paperList.map((paper) => axios.get(`${API}/tags/papers/${paper.id}`)));
        const next = {};
        paperList.forEach((paper, index) => {
            if (results[index].status === "fulfilled") {
                const data = results[index].value.data;
                next[paper.id] = Array.isArray(data) ? data : data.tags || [];
            }
        });
        setPaperTags(next);
    }, []);
    const loadSavedPapers = useCallback(async () => {
        try {
            const response = await axios.get(`${API}/papers`);
            setSavedPapers(response.data);
            await loadPaperTags(response.data);
        }
        catch (error) {
            console.error("Error loading papers:", error);
        }
    }, [loadPaperTags]);
    const loadTags = useCallback(async () => {
        try {
            const response = await axios.get(`${API}/tags`);
            setTags(Array.isArray(response.data) ? response.data : response.data.tags || []);
        }
        catch (error) {
            setTagNotice(errorText(error, "Could not load tags."));
        }
    }, []);
    const createTag = async (event) => {
        event.preventDefault();
        if (!newTagName.trim())
            return;
        setTagBusy(true);
        setTagNotice("");
        try {
            await axios.post(`${API}/tags`, { name: newTagName.trim() });
            setNewTagName("");
            await loadTags();
        }
        catch (error) {
            setTagNotice(errorText(error, "Could not create tag."));
        }
        finally {
            setTagBusy(false);
        }
    };
    const addTagToPaper = async (paperId) => {
        const tagId = selectedTagByPaper[paperId];
        if (!tagId)
            return;
        setTagBusy(true);
        setTagNotice("");
        try {
            await axios.post(`${API}/tags/papers/${paperId}/${tagId}`);
            await loadPaperTags(savedPapers);
            setSelectedTagByPaper((previous) => ({ ...previous, [paperId]: "" }));
        }
        catch (error) {
            setTagNotice(errorText(error, "Could not add tag to paper."));
        }
        finally {
            setTagBusy(false);
        }
    };
    const removeTagFromPaper = async (paperId, tagId) => {
        setTagBusy(true);
        setTagNotice("");
        try {
            await axios.delete(`${API}/tags/papers/${paperId}/${tagId}`);
            await loadPaperTags(savedPapers);
        }
        catch (error) {
            setTagNotice(errorText(error, "Could not remove tag."));
        }
        finally {
            setTagBusy(false);
        }
    };
    const deleteTag = async (tagId) => {
        if (!window.confirm("Delete this tag from all papers?"))
            return;
        setTagBusy(true);
        setTagNotice("");
        try {
            await axios.delete(`${API}/tags/${tagId}`);
            if (String(tagFilter) === String(tagId))
                setTagFilter("all");
            await Promise.all([loadTags(), loadPaperTags(savedPapers)]);
        }
        catch (error) {
            setTagNotice(errorText(error, "Could not delete tag."));
        }
        finally {
            setTagBusy(false);
        }
    };
    useEffect(() => {
        if (token) {
            // The loaders only set state after their request resolves.
            // eslint-disable-next-line react-hooks/set-state-in-effect
            loadCollections();
            loadSavedPapers();
            loadTags();
        }
    }, [token, loadCollections, loadSavedPapers, loadTags]);
    const createCollection = async (e) => {
        e.preventDefault();
        if (!name.trim())
            return;
        setCollectionNotice("");
        try {
            await axios.post(`${API}/collections`, {
                name,
                description,
            });
            setName("");
            setDescription("");
            await loadCollections();
        }
        catch (error) {
            setCollectionNotice(errorText(error, "Could not create collection."));
        }
    };
    const deleteCollection = async (id) => {
        if (!window.confirm("Delete this collection? Its papers stay in My Papers."))
            return;
        setCollectionNotice("");
        try {
            await axios.delete(`${API}/collections/${id}`);
            if (selectedCollection?.id === id) {
                setSelectedCollection(null);
                setPapers([]);
            }
            await loadCollections();
        }
        catch (error) {
            setCollectionNotice(errorText(error, "Could not delete collection."));
        }
    };
    const openCollection = async (collection) => {
        setCollectionNotice("");
        try {
            const response = await axios.get(`${API}/collections/${collection.id}/papers`);
            setSelectedCollection(collection);
            setPapers(response.data);
        }
        catch (error) {
            setCollectionNotice(errorText(error, "Could not open collection."));
        }
    };
    const removePaper = async (paperId) => {
        if (!selectedCollection)
            return;
        try {
            await axios.delete(`${API}/collections/${selectedCollection.id}/papers/${paperId}`);
            await openCollection(selectedCollection);
        }
        catch (error) {
            setCollectionNotice(errorText(error, "Could not remove paper."));
        }
    };
    const deletePaper = async (paper) => {
        if (!window.confirm(`Delete "${paper.title}" and its PDF from your library?`))
            return;
        setAnalysisNotice("");
        setDeletingPaperId(paper.id);
        try {
            await axios.delete(`${API}/papers/${paper.id}`);
            setSavedPapers((current) => current.filter((item) => item.id !== paper.id));
            const clearIfDeleted = (current) => current === String(paper.id) ? "" : current;
            setUploadPaperId(clearIfDeleted);
            setSemanticPaperId(clearIfDeleted);
            setAiPaperId(clearIfDeleted);
            setSummaryPaperId(clearIfDeleted);
            setComparePaperA(clearIfDeleted);
            setComparePaperB(clearIfDeleted);
        }
        catch (error) {
            setAnalysisNotice(errorText(error, "Could not delete paper."));
        }
        finally {
            setDeletingPaperId(null);
        }
    };
    const searchPapers = async (e) => {
        e.preventDefault();
        if (!searchQuery.trim())
            return;
        try {
            setSearching(true);
            setSearchResults([]);
            setCollectionChoices({});
            setSearchMessage("");
            setAnalysisNotice("");
            const response = await axios.get(`${API}/search`, {
                params: {
                    q: searchQuery,
                },
            });
            const results = response.data.results || [];
            setSearchResults(results);
            if (results.length === 0) {
                setSearchMessage("No papers matched your search. Try different keywords.");
            }
        }
        catch (error) {
            setSearchMessage(errorText(error, "Search failed. Please try again."));
        }
        finally {
            setSearching(false);
        }
    };
    const runSemanticSearch = async (e) => {
        e.preventDefault();
        setSemanticMessage("");
        setSemanticResults([]);
        if (!semanticPaperId) {
            setSemanticMessage("Please select an uploaded research paper first.");
            return;
        }
        if (!semanticQuery.trim()) {
            setSemanticMessage("Please enter something you want to search for.");
            return;
        }
        try {
            setSemanticSearching(true);
            const response = await axios.get(`${API}/semantic-search`, {
                params: {
                    q: semanticQuery,
                    paper_id: Number(semanticPaperId),
                    limit: 5,
                },
            });
            const results = response.data.results || [];
            setSemanticResults(results);
            if (results.length === 0) {
                setSemanticMessage("No matching sections were found in this paper.");
            }
        }
        catch (error) {
            console.error("Semantic search error:", error);
            setSemanticMessage(errorText(error, "Semantic search failed. Please try again."));
        }
        finally {
            setSemanticSearching(false);
        }
    };
    const savePaper = async (paper, index) => {
        const collectionId = collectionChoices[index];
        setAnalysisNotice("");
        try {
            const createResponse = await axios.post(`${API}/papers`, {
                title: paper.title,
                authors: paper.authors || null,
                abstract: paper.abstract || null,
                year: paper.year || null,
                source: paper.source || null,
                url: paper.url || null,
                pdf_path: paper.pdf_path || null,
            });
            if (collectionId) {
                await axios.post(`${API}/collections/${collectionId}/papers`, {
                    paper_id: createResponse.data.id,
                });
            }
            const collection = collections.find((item) => String(item.id) === String(collectionId));
            setAnalysisNotice(`Saved "${paper.title}" to ${collection ? collection.name : "My Papers"}.`);
            await loadSavedPapers();
        }
        catch (error) {
            setAnalysisNotice(errorText(error, "Could not save this paper."));
        }
    };
    const analyzeSavedPaper = async (paper) => {
        if (!paper?.id)
            return;
        setAnalysisNotice("");
        setAnalyzingPaperId(paper.id);
        try {
            if (!paper.pdf_path) {
                await axios.post(`${API}/papers/${paper.id}/import-open-access`, null, {
                    timeout: 120000,
                });
            }
            await loadSavedPapers();
            setAiPaperId(String(paper.id));
            setAiMode("qa");
            setAiAnswer(null);
            setAiMessage("");
            setActivePage("ai");
        }
        catch (error) {
            setAnalysisNotice(errorText(error, "Automatic PDF retrieval failed. You can upload the PDF manually."));
        }
        finally {
            setAnalyzingPaperId(null);
        }
    };
    const analyzeSearchResult = async (paper, index) => {
        setAnalysisNotice("");
        setAnalyzingSearchIndex(index);
        try {
            let saved = savedPapers.find((item) => item.url && item.url === paper.url);
            if (!saved) {
                const response = await axios.post(`${API}/papers`, {
                    title: paper.title,
                    authors: paper.authors || null,
                    abstract: paper.abstract || null,
                    year: paper.year || null,
                    source: paper.source || null,
                    url: paper.url || null,
                    pdf_path: null,
                });
                saved = response.data;
                await loadSavedPapers();
            }
            await analyzeSavedPaper(saved);
        }
        catch (error) {
            setAnalysisNotice(errorText(error, "Could not save this paper for analysis."));
        }
        finally {
            setAnalyzingSearchIndex(null);
        }
    };
    const uploadPDF = async (e) => {
        e.preventDefault();
        if (!uploadPaperId) {
            setUploadMessage("Please select a research paper.");
            return;
        }
        if (!uploadFile) {
            setUploadMessage("Please choose a PDF file.");
            return;
        }
        if (uploadFile.type &&
            uploadFile.type !== "application/pdf") {
            setUploadMessage("Please choose a valid PDF file.");
            return;
        }
        try {
            setUploading(true);
            setUploadMessage("");
            const formData = new FormData();
            formData.append("paper_id", uploadPaperId);
            formData.append("file", uploadFile);
            const response = await axios.post(`${API}/upload`, formData, {
                headers: {
                    "Content-Type": "multipart/form-data",
                },
            });
            setUploadMessage(`PDF uploaded successfully! ${response.data.chunks_stored ?? 0} chunks processed for semantic search and AI.`);
            setUploadFile(null);
            const uploadedPaperId = uploadPaperId;
            setUploadPaperId("");
            const fileInput = document.getElementById("pdf-file");
            if (fileInput) {
                fileInput.value = "";
            }
            await loadSavedPapers();
            setSemanticPaperId(String(uploadedPaperId));
            console.log("Upload result:", response.data);
        }
        catch (error) {
            console.error("Error uploading PDF:", error);
            setUploadMessage(errorText(error, "Could not upload PDF. Please try again."));
        }
        finally {
            setUploading(false);
        }
    };
    const askAI = async (e) => {
        e.preventDefault();
        setAiMessage("");
        setAiAnswer(null);
        if (!aiPaperId || !aiQuestion.trim()) {
            setAiMessage("Choose an uploaded paper and enter a question.");
            return;
        }
        try {
            setAiLoading(true);
            const response = await axios.post(`${API}/ai/ask`, {
                paper_id: Number(aiPaperId),
                question: aiQuestion.trim(),
            });
            setAiAnswer(response.data);
        }
        catch (error) {
            setAiMessage(errorText(error, "AI question failed."));
        }
        finally {
            setAiLoading(false);
        }
    };
    const summarizePaper = async () => {
        setAiMessage("");
        setSummaryResult(null);
        if (!summaryPaperId) {
            setAiMessage("Choose an uploaded paper to summarize.");
            return;
        }
        try {
            setAiLoading(true);
            const response = await axios.post(`${API}/ai/summarize`, {
                paper_id: Number(summaryPaperId),
            });
            setSummaryResult(response.data);
        }
        catch (error) {
            setAiMessage(errorText(error, "Paper summarization failed."));
        }
        finally {
            setAiLoading(false);
        }
    };
    const comparePapers = async () => {
        setAiMessage("");
        setCompareResult(null);
        if (!comparePaperA || !comparePaperB) {
            setAiMessage("Choose two uploaded papers to compare.");
            return;
        }
        if (Number(comparePaperA) === Number(comparePaperB)) {
            setAiMessage("Please choose two different papers.");
            return;
        }
        try {
            setAiLoading(true);
            const response = await axios.post(`${API}/ai/compare`, {
                paper_a_id: Number(comparePaperA),
                paper_b_id: Number(comparePaperB),
            });
            setCompareResult(response.data);
        }
        catch (error) {
            setAiMessage(errorText(error, "Paper comparison failed."));
        }
        finally {
            setAiLoading(false);
        }
    };
    const uploadedPapers = savedPapers.filter((paper) => paper.pdf_path);
    const favoriteCount = savedPapers.filter((paper) => paper.is_starred).length;
    const visiblePapers = savedPapers
        .filter((paper) => paperFilter === "all" ||
        (paperFilter === "starred" && paper.is_starred) ||
        (paperFilter === "pinned" && paper.is_pinned))
        .filter((paper) => tagFilter === "all" ||
        (paperTags[paper.id] || []).some((tag) => String(tag.id) === String(tagFilter)))
        .sort((a, b) => Number(b.is_pinned) - Number(a.is_pinned));
    const getPaperTitle = (paperId) => {
        const paper = savedPapers.find((item) => Number(item.id) === Number(paperId));
        return paper?.title || "Research Paper";
    };
    const formatDistance = (distance) => {
        if (distance === undefined || distance === null) {
            return null;
        }
        const number = Number(distance);
        if (Number.isNaN(number)) {
            return null;
        }
        return number.toFixed(4);
    };
    const formatSourceExcerpt = (value) => {
        const cleaned = String(value || "").replace(/\s+/g, " ").trim();
        if (cleaned.length <= 320)
            return cleaned;
        const boundary = cleaned.lastIndexOf(". ", 320);
        const end = boundary > 140 ? boundary + 1 : 320;
        return cleaned.slice(0, end).trimEnd() + "…";
    };
    const navigate = (page) => {
        setActivePage(page);
        setSelectedCollection(null);
    };
    if (!token || !currentUser) {
        return (<div className="auth-page">
        <div className="auth-card">
          <div className="auth-brand">
            <div className="logo-icon">R</div>

            <div>
              <h1>ResearchIQ</h1>
              <p>Research Assistant</p>
            </div>
          </div>

          <div className="auth-heading">
            <h2>
              {authMode === "login"
                ? "Welcome Back"
                : "Create Account"}
            </h2>

            <p>
              {authMode === "login"
                ? "Sign in to continue to ResearchIQ."
                : "Register to start organizing and analyzing research."}
            </p>
          </div>

          <form className="auth-form" onSubmit={handleAuthSubmit}>
            {authMode === "register" && (<div className="form-group">
                <label htmlFor="auth-name">Name</label>

                <input id="auth-name" type="text" value={authName} onChange={(e) => setAuthName(e.target.value)} placeholder="Your name" autoComplete="name"/>
              </div>)}

            <div className="form-group">
              <label htmlFor="auth-email">Email</label>

              <input id="auth-email" type="email" value={authEmail} onChange={(e) => setAuthEmail(e.target.value)} placeholder="you@example.com" autoComplete="email"/>
            </div>

            <div className="form-group">
              <label htmlFor="auth-password">Password</label>

              <input id="auth-password" type="password" value={authPassword} onChange={(e) => setAuthPassword(e.target.value)} placeholder="Enter your password" autoComplete={authMode === "login"
                ? "current-password"
                : "new-password"}/>
            </div>

            {authMessage && (<div className="semantic-message">
                {authMessage}
              </div>)}

            <button className="primary-button auth-submit" type="submit" disabled={authLoading}>
              {authLoading
                ? "Please wait..."
                : authMode === "login"
                    ? "Sign In"
                    : "Create Account"}
            </button>
          </form>

          <div className="auth-switch">
            <span>
              {authMode === "login"
                ? "Don't have an account?"
                : "Already have an account?"}
            </span>

            <button type="button" className="text-button" onClick={() => {
                setAuthMode(authMode === "login"
                    ? "register"
                    : "login");
                setAuthMessage("");
                setAuthPassword("");
            }}>
              {authMode === "login"
                ? "Register"
                : "Sign In"}
            </button>
          </div>
        </div>
      </div>);
    }
    const displayName = currentUser?.name || "ResearchIQ User";
    const avatarLetter = displayName.charAt(0).toUpperCase();
    return (<div className="research-app">
      
      <aside className="sidebar">
        <div className="logo-area">
          <div className="logo-icon">R</div>

          <div>
            <h1>ResearchIQ</h1>
            <span>Research Assistant</span>
          </div>
        </div>

        <nav>
          <SidebarButton activePage={activePage} onNavigate={navigate} page="dashboard" icon="▦">
            Dashboard
          </SidebarButton>

          <SidebarButton activePage={activePage} onNavigate={navigate} page="search" icon="⌕">
            Search Papers
          </SidebarButton>

          <SidebarButton activePage={activePage} onNavigate={navigate} page="semantic" icon="◎">
            Semantic Search
          </SidebarButton>

          <SidebarButton activePage={activePage} onNavigate={navigate} page="collections" icon="▣">
            Collections
          </SidebarButton>

          <SidebarButton activePage={activePage} onNavigate={navigate} page="papers" icon="▤">
            My Papers
          </SidebarButton>

          <SidebarButton activePage={activePage} onNavigate={navigate} page="upload" icon="↑">
            Upload PDF
          </SidebarButton>

          <SidebarButton activePage={activePage} onNavigate={navigate} page="ai" icon="✦">
            AI Assistant
          </SidebarButton>
        </nav>

        <div className="sidebar-bottom">
          <SidebarButton activePage={activePage} onNavigate={navigate} page="profile" icon="○">
            Profile
          </SidebarButton>

          <button className="nav-item" type="button" onClick={logout}>
            <span className="nav-icon">↪</span>
            <span>Logout</span>
          </button>
        </div>
      </aside>

      
      <div className="main-area">
        <header className="topbar">
          <div>
            <h2>
              {activePage === "dashboard" && "Dashboard"}
              {activePage === "search" && "Search Papers"}
              {activePage === "semantic" &&
            "Semantic Search"}
              {activePage === "collections" &&
            "My Collections"}
              {activePage === "papers" && "My Papers"}
              {activePage === "upload" && "Upload PDF"}
              {activePage === "ai" && "AI Assistant"}
              {activePage === "profile" && "Profile"}
            </h2>
          </div>

          <div className="user-area">
            <div className="avatar">{avatarLetter}</div>

            <div>
              <strong>{displayName}</strong>
              <span>{currentUser?.email || "Student"}</span>
            </div>
          </div>
        </header>

        <main className="content">
          
          {activePage === "dashboard" && (<>
              <div className="page-heading">
                <div>
                  <h1>Welcome to ResearchIQ!</h1>

                  <p>
                    Manage your research papers and explore
                    academic literature.
                  </p>
                </div>

                <button className="primary-button" onClick={() => setActivePage("search")}>
                  Search Papers
                </button>
              </div>

              <div className="stats-grid">
                <div className="stat-card">
                  <div className="stat-icon">▣</div>

                  <div>
                    <span>Collections</span>
                    <h2>{collections.length}</h2>
                  </div>
                </div>

                <div className="stat-card">
                  <div className="stat-icon">▤</div>

                  <div>
                    <span>Saved Papers</span>
                    <h2>{savedPapers.length}</h2>
                  </div>
                </div>

                <div className="stat-card">
                  <div className="stat-icon">↑</div>

                  <div>
                    <span>Uploaded PDFs</span>
                    <h2>{uploadedPapers.length}</h2>
                  </div>
                </div>

                <div className="stat-card">
                  <div className="stat-icon">★</div>

                  <div>
                    <span>Favorites</span>
                    <h2>{favoriteCount}</h2>
                  </div>
                </div>
              </div>

              <div className="dashboard-grid">
                
                <div className="panel">
                  <div className="panel-header">
                    <h3>Recent Papers</h3>

                    <button className="text-button" onClick={() => setActivePage("papers")}>
                      View all →
                    </button>
                  </div>

                  {savedPapers.length === 0 ? (<div className="empty-state">
                      <div className="empty-icon">▤</div>

                      <h3>No saved papers yet</h3>

                      <p>
                        Search for research papers and save the
                        ones you're interested in.
                      </p>
                    </div>) : (savedPapers
                .slice(-4)
                .reverse()
                .map((paper) => (<div className="recent-item" key={paper.id}>
                          <div className="paper-small-icon">
                            ▤
                          </div>

                          <div>
                            <strong>{paper.title}</strong>

                            <p>
                              {paper.authors ||
                    "Unknown author"}
                            </p>
                          </div>
                        </div>)))}
                </div>

                
                <div className="panel">
                  <div className="panel-header">
                    <h3>Recent Collections</h3>

                    <button className="text-button" onClick={() => setActivePage("collections")}>
                      View all →
                    </button>
                  </div>

                  {collections.length === 0 ? (<div className="empty-state">
                      <div className="empty-icon">▣</div>

                      <h3>No collections yet</h3>

                      <p>
                        Create collections to organize your
                        research.
                      </p>
                    </div>) : (collections
                .slice(-4)
                .reverse()
                .map((collection) => (<div className="recent-item" key={collection.id}>
                          <div className="collection-small-icon">
                            ▣
                          </div>

                          <div>
                            <strong>
                              {collection.name}
                            </strong>

                            <p>
                              {collection.description ||
                    "Research collection"}
                            </p>
                          </div>
                        </div>)))}
                </div>
              </div>
            </>)}

          
          {activePage === "search" && (<>
              <div className="page-heading">
                <div>
                  <h1>Search Papers</h1>

                  <p>
                    Search academic research papers using
                    OpenAlex and Crossref.
                  </p>
                </div>
              </div>

              <div className="search-panel">
                <form className="search-form" onSubmit={searchPapers}>
                  <input type="text" placeholder="Search by title, keyword, or topic..." value={searchQuery} onChange={(e) => setSearchQuery(e.target.value)}/>

                  <button className="primary-button" type="submit" disabled={searching}>
                    {searching
                ? "Searching..."
                : "Search"}
                  </button>
                </form>
              </div>

              {searchMessage && <div className="semantic-message" role="status">{searchMessage}</div>}

              {searchResults.length > 0 && (<div className="results-heading">
                  <h3>
                    Search Results (
                    {searchResults.length})
                  </h3>

                  <span>Sort by: Relevance</span>
                </div>)}

              {analysisNotice && <div className="semantic-message">{analysisNotice}</div>}
              <div className="results-list">
                {searchResults.map((paper, index) => (<div className="paper-card" key={`${paper.title}-${index}`}>
                    <div className="paper-content">
                      <h3>{paper.title}</h3>
                      <p className="authors">
                        {paper.authors ||
                    "Authors unavailable"}
                      </p>

                      <div className="paper-meta">
                        {paper.year && (<span>{paper.year}</span>)}

                        <span>
                          {paper.source || "OpenAlex"}
                        </span>
                      </div>

                      {paper.abstract && (<p className="abstract">
                          {paper.abstract}
                        </p>)}

                      <div className="paper-actions">
                        {paper.url && (<a className="outline-button" href={paper.url} target="_blank" rel="noopener noreferrer">
                            View Details
                          </a>)}

                        <select value={collectionChoices[index] || ""} onChange={(e) => setCollectionChoices({
                    ...collectionChoices,
                    [index]: e.target.value,
                })}>
                          <option value="">
                            No collection
                          </option>

                          {collections.map((collection) => (<option key={collection.id} value={collection.id}>
                                {collection.name}
                              </option>))}
                        </select>

                        <button className="primary-button small" type="button" onClick={() => savePaper(paper, index)}>
                          Save Paper
                        </button>
                        <button className="outline-button" type="button" disabled={analyzingSearchIndex !== null || analyzingPaperId !== null} onClick={() => analyzeSearchResult(paper, index)}>
                          {analyzingSearchIndex === index ? "Finding PDF..." : "Analyze with AI"}
                        </button>
                      </div>
                    </div>
                  </div>))}
              </div>
            </>)}

          
          {activePage === "semantic" && (<>
              <div className="page-heading">
                <div>
                  <h1>Semantic Search</h1>

                  <p>
                    Search inside your uploaded research
                    papers by meaning, not just exact words.
                  </p>
                </div>
              </div>

              {uploadedPapers.length === 0 ? (<div className="panel empty-state">
                  <div className="empty-icon">◎</div>

                  <h3>No searchable PDFs yet</h3>

                  <p>
                    Upload and process a PDF before using
                    semantic search.
                  </p>

                  <br />

                  <button className="primary-button" type="button" onClick={() => setActivePage("upload")}>
                    Upload PDF
                  </button>
                </div>) : (<>
                  <div className="semantic-search-card">
                    <div className="semantic-search-header">
                      <div className="large-feature-icon">
                        ◎
                      </div>

                      <div>
                        <h2>Search Inside a Paper</h2>

                        <p>
                          Ask about a concept, method, result,
                          or topic contained in an uploaded
                          PDF.
                        </p>
                      </div>
                    </div>

                    <form className="semantic-search-form" onSubmit={runSemanticSearch}>
                      <div className="form-group">
                        <label htmlFor="semantic-paper">
                          Research Paper
                        </label>

                        <select id="semantic-paper" value={semanticPaperId} onChange={(e) => {
                    setSemanticPaperId(e.target.value);
                    setSemanticResults([]);
                    setSemanticMessage("");
                }}>
                          <option value="">
                            Choose an uploaded PDF
                          </option>

                          {uploadedPapers.map((paper) => (<option key={paper.id} value={paper.id}>
                              {paper.title}
                            </option>))}
                        </select>
                      </div>

                      <div className="form-group">
                        <label htmlFor="semantic-query">
                          What are you looking for?
                        </label>

                        <textarea id="semantic-query" value={semanticQuery} onChange={(e) => {
                    setSemanticQuery(e.target.value);
                    setSemanticMessage("");
                }} placeholder="Example: How does the transformer use attention?" rows="4"/>
                      </div>

                      <button type="submit" className="primary-button semantic-search-button" disabled={semanticSearching}>
                        {semanticSearching
                    ? "Searching PDF..."
                    : "Search PDF"}
                      </button>
                    </form>

                    {semanticMessage && (<div className="semantic-message">
                        {semanticMessage}
                      </div>)}
                  </div>

                  {semanticSearching && (<div className="panel semantic-loading">
                      <div className="empty-icon">⌕</div>

                      <h3>Searching the paper...</h3>

                      <p>
                        ResearchIQ is comparing your question
                        with the PDF content.
                      </p>
                    </div>)}

                  {!semanticSearching &&
                    semanticResults.length > 0 && (<>
                        <div className="results-heading semantic-results-heading">
                          <div>
                            <h3>
                              Most Relevant Sections
                            </h3>

                            <p>
                              {semanticResults.length}{" "}
                              matches found in{" "}
                              <strong>
                                {getPaperTitle(semanticPaperId)}
                              </strong>
                            </p>
                          </div>

                          <span>
                            Ranked by semantic similarity
                          </span>
                        </div>

                        <div className="results-list">
                          {semanticResults.map((result, index) => {
                        const chunkIndex = result.metadata
                            ?.chunk_index;
                        const pageNumber = result.metadata?.page_number;
                        const distance = formatDistance(result.distance);
                        return (<div className="semantic-result-card" key={`semantic-result-${index}`}>
                                  <div className="semantic-result-top">
                                    <div className="semantic-result-number">
                                      {index + 1}
                                    </div>

                                    <div className="semantic-result-info">
                                      <h3>
                                        Relevant Section{" "}
                                        {index + 1}
                                      </h3>

                                      <div className="paper-meta">
                                        {pageNumber && <span>Page {pageNumber}</span>}

                                        {chunkIndex !==
                                undefined &&
                                chunkIndex !==
                                    null && (<span>
                                              PDF Chunk{" "}
                                              {Number(chunkIndex) + 1}
                                            </span>)}

                                        {distance && (<span>
                                            Distance:{" "}
                                            {distance}
                                          </span>)}
                                      </div>
                                    </div>
                                  </div>

                                  <div className="semantic-text">
                                    {result.text}
                                  </div>
                                </div>);
                    })}
                        </div>
                      </>)}
                </>)}
            </>)}

          
          {activePage === "collections" && collectionNotice && (<div className="semantic-message" role="alert">{collectionNotice}</div>)}

          {activePage === "collections" &&
            !selectedCollection && (<>
                <div className="page-heading">
                  <div>
                    <h1>My Collections</h1>
                    <p>Organize your saved papers.</p>
                  </div>
                </div>

                <div className="create-card">
                  <h3>+ New Collection</h3>

                  <form className="collection-form" onSubmit={createCollection}>
                    <input type="text" placeholder="Collection name" value={name} onChange={(e) => setName(e.target.value)}/>

                    <textarea placeholder="Description" value={description} onChange={(e) => setDescription(e.target.value)}/>

                    <button className="primary-button" type="submit">
                      Create Collection
                    </button>
                  </form>
                </div>

                <div className="collection-grid">
                  {collections.map((collection) => (<div className="collection-card" key={collection.id}>
                      <div className="collection-icon">
                        ▣
                      </div>

                      <h3>{collection.name}</h3>

                      <p>
                        {collection.description ||
                    "No description"}
                      </p>

                      <div className="collection-actions">
                        <button className="primary-button small" type="button" onClick={() => openCollection(collection)}>
                          View Papers
                        </button>

                        <button className="danger-button" type="button" onClick={() => deleteCollection(collection.id)}>
                          Delete
                        </button>
                      </div>
                    </div>))}
                </div>
              </>)}

          
          {activePage === "collections" &&
            selectedCollection && (<>
                <button className="back-button" type="button" onClick={() => {
                setSelectedCollection(null);
                setPapers([]);
            }}>
                  ← Back to Collections
                </button>

                <div className="page-heading">
                  <div>
                    <h1>{selectedCollection.name}</h1>

                    <p>
                      {selectedCollection.description}
                    </p>
                  </div>
                </div>

                {papers.length === 0 ? (<div className="panel empty-state">
                    <div className="empty-icon">▤</div>

                    <h3>
                      No papers in this collection
                    </h3>

                    <p>
                      Search for papers and save them to this
                      collection.
                    </p>
                  </div>) : (<div className="results-list">
                    {papers.map((paper) => (<div className="paper-card" key={paper.id}>
                        <h3>{paper.title}</h3>

                        <p className="authors">
                          {paper.authors}
                        </p>

                        <div className="paper-meta">
                          {paper.year && (<span>{paper.year}</span>)}

                          {paper.source && (<span>{paper.source}</span>)}
                        </div>

                        {paper.abstract && (<p className="abstract">
                            {paper.abstract}
                          </p>)}

                        <div className="paper-actions">
                         {paper.pdf_path && (<button className="outline-button" type="button" onClick={() => openPDFViewer(paper)}>
                             Read PDF
                           </button>)}

                          {paper.url && (<a className="outline-button" href={paper.url} target="_blank" rel="noopener noreferrer">
                              View Paper
                            </a>)}

                          {paper.pdf_path && (<button className="primary-button small" type="button" onClick={() => {
                            setSemanticPaperId(String(paper.id));
                            setSemanticQuery("");
                            setSemanticResults([]);
                            setSemanticMessage("");
                            setActivePage("semantic");
                        }}>
                              Search PDF
                            </button>)}

                          <button className="danger-button" type="button" onClick={() => removePaper(paper.id)}>
                            Remove
                          </button>
                        </div>
                      </div>))}
                  </div>)}
              </>)}

          
          {activePage === "papers" && (<>
              <div className="page-heading">
                <div>
                  <h1>My Papers</h1>

                  <p>
                    View research papers saved to
                    ResearchIQ.
                  </p>
                </div>
              </div>

              {analysisNotice && <div className="semantic-message">{analysisNotice}</div>}
              {tagNotice && <div className="semantic-message">{tagNotice}</div>}
              <div className="panel" style={{ marginBottom: 16, padding: 16 }}>
                <h3 style={{ marginTop: 0 }}>Manage Tags</h3>
                <form onSubmit={createTag} style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                  <input aria-label="New tag name" placeholder="New tag (e.g. Machine Learning)" value={newTagName} onChange={(event) => setNewTagName(event.target.value)} maxLength={60}/>
                  <button className="primary-button small" type="submit" disabled={tagBusy || !newTagName.trim()}>Create Tag</button>
                </form>
                <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginTop: 12 }}>
                  {tags.map((tag) => (<span key={tag.id} className="outline-button" style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
                      {tag.name}
                      <button type="button" disabled={tagBusy} onClick={() => deleteTag(tag.id)} aria-label={`Delete ${tag.name}`} title="Delete tag from all papers" style={{ border: 0, background: "transparent", cursor: "pointer" }}>×</button>
                    </span>))}
                </div>
              </div>
              <div style={{ display: "flex", gap: 8, marginBottom: 16, flexWrap: "wrap", alignItems: "center" }}>
                <label htmlFor="tag-filter">Filter by tag:</label>
                <select id="tag-filter" value={tagFilter} onChange={(event) => setTagFilter(event.target.value)}>
                  <option value="all">All tags</option>
                  {tags.map((tag) => <option key={tag.id} value={String(tag.id)}>{tag.name}</option>)}
                </select>
              </div>
              <div style={{ display: "flex", gap: 8, marginBottom: 16, flexWrap: "wrap" }}>
                <button type="button" className="outline-button" onClick={() => setPaperFilter("all")}>All papers</button>
                <button type="button" className="outline-button" onClick={() => setPaperFilter("starred")}>★ Favorites</button>
                <button type="button" className="outline-button" onClick={() => setPaperFilter("pinned")}>📌 Pinned</button>
              </div>
              {savedPapers.length === 0 ? (<div className="panel empty-state">
                  <div className="empty-icon">▤</div>

                  <h3>No papers saved</h3>

                  <p>
                    Search for research papers to start your
                    library.
                  </p>
                </div>) : (<div className="results-list">
                  {visiblePapers.length === 0 && (<div className="semantic-message">
                      No papers match these filters.
                    </div>)}
                  {visiblePapers.map((paper) => (<div className="paper-card" key={paper.id}>
                      <div style={{
                        display: "flex",
                        gap: 8,
                        marginBottom: 12,
                        flexWrap: "wrap",
                    }}>
                      <button type="button" className="outline-button" disabled={flagSavingId === paper.id} onClick={() => updatePaperFlag(paper, "is_starred")}>
                        {paper.is_starred ? "★ Favorited" : "☆ Favorite"}
                      </button>

                      <button type="button" className="outline-button" disabled={flagSavingId === paper.id} onClick={() => updatePaperFlag(paper, "is_pinned")}>
                        {paper.is_pinned ? "📌 Pinned" : "Pin paper"}
                      </button>
                    </div>
                      <h3>{paper.title}</h3>
                      <div style={{ display: "flex", flexWrap: "wrap", gap: 8, margin: "10px 0" }}>
                        {(paperTags[paper.id] || []).map((tag) => (<span key={tag.id} className="outline-button" style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                            {tag.name}
                            <button type="button" disabled={tagBusy} onClick={() => removeTagFromPaper(paper.id, tag.id)} aria-label={`Remove ${tag.name} from ${paper.title}`} style={{ border: 0, background: "transparent", cursor: "pointer" }}>×</button>
                          </span>))}
                      </div>
                      <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 12 }}>
                        <select aria-label={`Choose tag for ${paper.title}`} value={selectedTagByPaper[paper.id] || ""} onChange={(event) => setSelectedTagByPaper((previous) => ({ ...previous, [paper.id]: event.target.value }))}>
                          <option value="">Choose tag</option>
                          {tags.filter((tag) => !(paperTags[paper.id] || []).some((attached) => String(attached.id) === String(tag.id))).map((tag) => <option key={tag.id} value={String(tag.id)}>{tag.name}</option>)}
                        </select>
                        <button type="button" className="outline-button" disabled={tagBusy || !selectedTagByPaper[paper.id]} onClick={() => addTagToPaper(paper.id)}>Add Tag</button>
                      </div>

                      <p className="authors">
                        {paper.authors}
                      </p>

                      <div className="paper-meta">
                        {paper.year && (<span>{paper.year}</span>)}

                        {paper.source && (<span>{paper.source}</span>)}

                        {paper.pdf_path && (<span>PDF Uploaded</span>)}
                      </div>

                       <div className="paper-actions">
                         <button className="primary-button small" type="button" disabled={analyzingPaperId !== null || analyzingSearchIndex !== null} onClick={() => analyzeSavedPaper(paper)}>
                           {analyzingPaperId === paper.id ? "Finding PDF..." : "Analyze with AI"}
                         </button>
                        {paper.url && (<a className="outline-button" href={paper.url} target="_blank" rel="noopener noreferrer">
                            View Paper
                          </a>)}

                        {!paper.pdf_path && (<button className="primary-button small" type="button" onClick={() => {
                            setUploadPaperId(String(paper.id));
                            setUploadMessage("");
                            setActivePage("upload");
                        }}>
                            Upload PDF
                          </button>)}

                        {paper.pdf_path && (<button className="primary-button small" type="button" onClick={() => {
                            setSemanticPaperId(String(paper.id));
                            setSemanticQuery("");
                            setSemanticResults([]);
                            setSemanticMessage("");
                            setActivePage("semantic");
                        }}>
                            Semantic Search
                          </button>)}

                        {paper.pdf_path && (<button className="outline-button" type="button" onClick={() => openPDFViewer(paper)}>
                            Read PDF
                          </button>)}

                        <button className="danger-button" type="button" disabled={deletingPaperId === paper.id} onClick={() => deletePaper(paper)}>
                          {deletingPaperId === paper.id ? "Deleting..." : "Delete"}
                        </button>
                      </div>
                    </div>))}
                </div>)}
            </>)}

          
          {activePage === "upload" && (<>
              <div className="page-heading">
                <div>
                  <h1>Upload PDF</h1>

                  <p>
                    Upload a research paper for semantic
                    search and AI analysis.
                  </p>
                </div>
              </div>

              <div className="upload-card">
                <div className="upload-card-header">
                  <div className="large-feature-icon">
                    ↑
                  </div>

                  <div>
                    <h2>Upload Research Paper</h2>

                    <p>
                      Select one of your saved papers and
                      attach its PDF file.
                    </p>
                  </div>
                </div>

                {savedPapers.length === 0 ? (<div className="empty-state">
                    <div className="empty-icon">▤</div>

                    <h3>No saved papers</h3>

                    <p>
                      You need to save a research paper
                      before uploading its PDF.
                    </p>

                    <button className="primary-button" type="button" onClick={() => setActivePage("search")}>
                      Search Papers
                    </button>
                  </div>) : (<form className="upload-form" onSubmit={uploadPDF}>
                    <div className="form-group">
                      <label htmlFor="paper-select">
                        Research Paper
                      </label>

                      <select id="paper-select" value={uploadPaperId} onChange={(e) => {
                    setUploadPaperId(e.target.value);
                    setUploadMessage("");
                }}>
                        <option value="">
                          Choose a saved paper
                        </option>

                        {savedPapers.map((paper) => (<option key={paper.id} value={paper.id}>
                            {paper.title}
                          </option>))}
                      </select>
                    </div>

                    <div className="upload-drop-zone">
                      <div className="upload-icon">
                        ↑
                      </div>

                      <h3>Select PDF File</h3>

                      <p>
                        Choose the PDF that belongs to the
                        selected research paper.
                      </p>

                      <label htmlFor="pdf-file" className="outline-button upload-file-button">
                        Choose PDF
                      </label>

                      <input id="pdf-file" type="file" accept=".pdf,application/pdf" onChange={(e) => {
                    setUploadFile(e.target.files?.[0] ||
                        null);
                    setUploadMessage("");
                }}/>

                      {uploadFile && (<div className="selected-file">
                          <div className="paper-small-icon">
                            ▤
                          </div>

                          <div>
                            <strong>
                              {uploadFile.name}
                            </strong>

                            <p>Ready to upload</p>
                          </div>
                        </div>)}
                    </div>

                    <button type="submit" className="primary-button upload-submit" disabled={uploading}>
                      {uploading
                    ? "Processing PDF..."
                    : "Upload & Process PDF"}
                    </button>

                    {uploadMessage && (<div className="upload-message">
                        {uploadMessage}
                      </div>)}
                  </form>)}

                {semanticPaperId &&
                uploadedPapers.some((paper) => Number(paper.id) ===
                    Number(semanticPaperId)) && (<div className="upload-semantic-action">
                      <button className="outline-button" type="button" onClick={() => setActivePage("semantic")}>
                        Search Uploaded PDF →
                      </button>
                    </div>)}
              </div>
            </>)}

          
          {activePage === "ai" && (<>
              <div className="page-heading">
                <div>
                  <h1>AI Research Assistant</h1>
                  <p>Ask questions, summarize papers, and compare research using your uploaded PDFs.</p>
                </div>
              </div>

              {uploadedPapers.length === 0 ? (<div className="panel empty-state">
                  <div className="empty-icon">✦</div>
                  <h3>No AI-ready papers yet</h3>
                  <p>Upload and process at least one PDF before using the AI Assistant.</p>
                  <br />
                  <button className="primary-button" onClick={() => setActivePage("upload")}>Upload PDF</button>
                </div>) : (<>
                  <div className="panel ai-tabs">
                    <button className={aiMode === "qa" ? "primary-button" : "outline-button"} onClick={() => { setAiMode("qa"); setAiMessage(""); }}>Ask a Question</button>
                    <button className={aiMode === "summary" ? "primary-button" : "outline-button"} onClick={() => { setAiMode("summary"); setAiMessage(""); }}>Summarize</button>
                    <button className={aiMode === "compare" ? "primary-button" : "outline-button"} onClick={() => { setAiMode("compare"); setAiMessage(""); }}>Compare Papers</button>
                  </div>

                  {aiMode === "qa" && (<div className="panel">
                      <h2>Ask About a Paper</h2>
                      <form className="semantic-search-form" onSubmit={askAI}>
                        <div className="form-group"><label>Research Paper</label><select value={aiPaperId} onChange={(e) => setAiPaperId(e.target.value)}><option value="">Choose an uploaded PDF</option>{uploadedPapers.map((paper) => <option key={paper.id} value={paper.id}>{paper.title}</option>)}</select></div>
                        <div className="form-group"><label>Your Question</label><textarea rows="4" value={aiQuestion} onChange={(e) => setAiQuestion(e.target.value)} placeholder="Example: What is the main contribution of this paper?"/></div>
                        <button className="primary-button" disabled={aiLoading}>{aiLoading ? "Thinking..." : "Ask ResearchIQ"}</button>
                      </form>
                      {aiAnswer && (<div className="ai-result-card">
                          <h3>Answer</h3>
                          <p>{aiAnswer.answer}</p>
                          {aiAnswer.sources?.length > 0 && (<>
                              <h4>Supporting PDF Sections</h4>
                              <p style={{ color: "#64748b", fontSize: "0.9rem" }}>
                                Retrieved passages from this PDF. These are supporting context, not verified citations for every claim.
                              </p>
                              {aiAnswer.sources.map((source, index) => (<div className="ai-source" key={index} style={{ marginBottom: "12px", padding: "14px", border: "1px solid #e2e8f0", borderRadius: "10px" }}>
                                  <strong>
                                    Source {index + 1}
                                    {Number.isInteger(source.metadata?.page_number) && source.metadata.page_number > 0
                                    ? ` · PDF page ${source.metadata.page_number}`
                                    : " · Page not available"}
                                  </strong>
                                  <p style={{ lineHeight: 1.6, whiteSpace: "normal", overflowWrap: "anywhere" }}>
                                    {formatSourceExcerpt(source.text)}
                                  </p>
                                  {String(source.text || "").replace(/\s+/g, " ").trim().length > 320 && (<details>
                                      <summary style={{ cursor: "pointer" }}>Show full retrieved passage</summary>
                                      <p style={{ lineHeight: 1.6, overflowWrap: "anywhere" }}>{source.text}</p>
                                    </details>)}
                                </div>))}
                            </>)}
                        </div>)}
                    </div>)}

                  {aiMode === "summary" && (<div className="panel">
                      <h2>Summarize a Paper</h2>
                      <div className="form-group"><label>Research Paper</label><select value={summaryPaperId} onChange={(e) => setSummaryPaperId(e.target.value)}><option value="">Choose an uploaded PDF</option>{uploadedPapers.map((paper) => <option key={paper.id} value={paper.id}>{paper.title}</option>)}</select></div>
                      <button className="primary-button" onClick={summarizePaper} disabled={aiLoading}>{aiLoading ? "Generating Summary..." : "Generate Summary"}</button>
                      {summaryResult && <div className="ai-result-card"><h3>{summaryResult.paper_title || "Paper Summary"}</h3><p>{summaryResult.summary}</p></div>}
                    </div>)}

                  {aiMode === "compare" && (<div className="panel">
                      <h2>Compare Two Papers</h2>
                      <div className="ai-compare-grid">
                        <div className="form-group"><label>Paper A</label><select value={comparePaperA} onChange={(e) => setComparePaperA(e.target.value)}><option value="">Choose first paper</option>{uploadedPapers.map((paper) => <option key={paper.id} value={paper.id}>{paper.title}</option>)}</select></div>
                        <div className="form-group"><label>Paper B</label><select value={comparePaperB} onChange={(e) => setComparePaperB(e.target.value)}><option value="">Choose second paper</option>{uploadedPapers.map((paper) => <option key={paper.id} value={paper.id}>{paper.title}</option>)}</select></div>
                      </div>
                      <button className="primary-button" onClick={comparePapers} disabled={aiLoading}>{aiLoading ? "Comparing..." : "Compare Papers"}</button>
                      {compareResult && <div className="ai-result-card"><h3>Research Comparison</h3><p>{compareResult.comparison}</p></div>}
                    </div>)}

                  {aiMessage && <div className="semantic-message">{aiMessage}</div>}
                </>)}
            </>)}

          
          {activePage === "profile" && (<div className="panel profile-card">
              <div className="large-feature-icon">{avatarLetter}</div>

              <h1>{displayName}</h1>
              <p>{currentUser.email}</p>

              <dl className="profile-details">
                {currentUser.created_at && (<div>
                    <dt>Member since</dt>
                    <dd>{new Date(currentUser.created_at).toLocaleDateString(undefined, { year: "numeric", month: "long", day: "numeric" })}</dd>
                  </div>)}
                <div><dt>Saved papers</dt><dd>{savedPapers.length}</dd></div>
                <div><dt>Uploaded PDFs</dt><dd>{uploadedPapers.length}</dd></div>
                <div><dt>Favorites</dt><dd>{favoriteCount}</dd></div>
                <div><dt>Collections</dt><dd>{collections.length}</dd></div>
                <div><dt>Tags</dt><dd>{tags.length}</dd></div>
              </dl>
            </div>)}
        </main>
      </div>
      {viewerPaper && (<div role="dialog" aria-modal="true" aria-label={`PDF viewer: ${viewerPaper.title}`} style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,0.7)", zIndex: 9999, display: "flex", flexDirection: "column", padding: 20 }}>
          <div style={{ background: "white", padding: 16, display: "flex", justifyContent: "space-between", alignItems: "center", gap: 16 }}>
            <strong>{viewerPaper.title}</strong>
            <button className="outline-button" type="button" onClick={closePDFViewer}>Close PDF</button>
          </div>
          {viewerLoading && <div style={{ background: "white", padding: 20 }}>Loading PDF...</div>}
          {viewerError && <div style={{ background: "white", padding: 20 }}>{viewerError}</div>}
          {viewerUrl && (<iframe src={viewerUrl} title={`PDF viewer: ${viewerPaper.title}`} style={{ width: "100%", flex: 1, border: "none", background: "white" }}/>)}
        </div>)}
    </div>);
}
export default App;