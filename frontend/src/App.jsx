import { Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import Overview from "./pages/Overview";
import UploadPage from "./pages/Upload";
import History from "./pages/History";
import Analytics from "./pages/Analytics";
import Workspace from "./pages/Workspace";
import Evaluation from "./pages/Evaluation";
import Landing from "./pages/Landing";

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route element={<Layout />}>
        <Route path="workspace" element={<Overview />} />
        <Route path="upload" element={<UploadPage />} />
        <Route path="history" element={<History />} />
        <Route path="analytics" element={<Analytics />} />
        <Route path="documents/:id" element={<Workspace />} />
        <Route path="evaluation" element={<Evaluation />} />
        <Route path="*" element={<Navigate to="/workspace" replace />} />
      </Route>
    </Routes>
  );
}
