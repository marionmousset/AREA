import { Navigate, Route, Routes } from 'react-router'
import ProtectedRoute from './ProtectedRoute'
import LoginPage from '../pages/LoginPage'
import RegisterPage from '../pages/RegisterPage'
import ServicesPage from '../pages/ServicesPage'
import WorkflowsPage from '../pages/WorkflowsPage'
import WorkflowCreatePage from '../pages/WorkflowCreatePage'
import WorkflowBuilderPage from '../pages/WorkflowBuilderPage'
import HistoryPage from '../pages/HistoryPage'
import NotFoundPage from '../pages/NotFoundPage'
import CheckInboxPage from '../pages/CheckInboxPage'
import LoginSuccessPage from '../pages/LoginSuccessPage'

export default function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<Navigate to="/workflows" replace />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/check-inbox" element={<CheckInboxPage />} />
      <Route path="/login-success" element={<LoginSuccessPage />} />
      <Route element={<ProtectedRoute />}>
        <Route path="/services" element={<ServicesPage />} />
        <Route path="/workflows" element={<WorkflowsPage />} />
        <Route path="/workflows/new" element={<WorkflowCreatePage />} />
        <Route path="/workflows/:id" element={<WorkflowBuilderPage />} />
        <Route path="/history" element={<HistoryPage />} />
      </Route>

      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  )
}