import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { ThemeProvider } from './context/ThemeContext';
import { ToastProvider } from './components/common/ToastProvider';
import { AppShell } from './components/layout/AppShell';
import { DashboardPage } from './pages/DashboardPage';
import { IncidentAnalyzerPage } from './pages/IncidentAnalyzerPage';
import { BeforeAfterPage } from './pages/BeforeAfterPage';
import { MemoryCenterPage } from './pages/MemoryCenterPage';
import { IncidentHistoryPage } from './pages/IncidentHistoryPage';
import { ChatAssistantPage } from './pages/ChatAssistantPage';
import { AnalyticsPage } from './pages/AnalyticsPage';

export function App() {
  return (
    <ThemeProvider>
      <ToastProvider>
        <BrowserRouter>
          <AppShell>
            <Routes>
              <Route path="/" element={<DashboardPage />} />
              <Route path="/analyzer" element={<IncidentAnalyzerPage />} />
              <Route path="/compare" element={<BeforeAfterPage />} />
              <Route path="/memory" element={<MemoryCenterPage />} />
              <Route path="/history" element={<IncidentHistoryPage />} />
              <Route path="/chat" element={<ChatAssistantPage />} />
              <Route path="/analytics" element={<AnalyticsPage />} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </AppShell>
        </BrowserRouter>
      </ToastProvider>
    </ThemeProvider>
  );
}

export default App;
