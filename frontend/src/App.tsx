import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import SearchesPage from './pages/SearchesPage'
import ResultsPage from './pages/ResultsPage'
import Layout from './components/Layout'

function App() {
  return (
    <BrowserRouter>
      <Layout>
        <Routes>
          <Route path="/" element={<Navigate to="/searches" replace />} />
          <Route path="/searches" element={<SearchesPage />} />
          <Route path="/results/:searchId" element={<ResultsPage />} />
        </Routes>
      </Layout>
    </BrowserRouter>
  )
}

export default App
