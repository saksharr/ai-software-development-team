import { BrowserRouter, Routes, Route } from 'react-router-dom';
import MainLayout from './components/layout/MainLayout';
import ProjectInputPage from './pages/ProjectInputPage';
import ResultsPage from './pages/ResultsPage';
import { GenerationProvider } from './context/GenerationContext';

export default function App() {
  return (
    <BrowserRouter>
      <GenerationProvider>
        <Routes>
          <Route element={<MainLayout />}>
            <Route path="/" element={<ProjectInputPage />} />
            <Route path="/results" element={<ResultsPage />} />
          </Route>
        </Routes>
      </GenerationProvider>
    </BrowserRouter>
  );
}