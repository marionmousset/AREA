import { Link } from 'react-router'
import AppRoutes from './routes/AppRoutes'

export default function App() {
  return (
    <>
      <nav>
        <Link to="/login">Login</Link>{' | '}
        <Link to="/services">Services</Link>{' | '}
        <Link to="/workflows">Workflows</Link>{' | '}
        <Link to="/workflows/42">Builder 42</Link>{' | '}
        <Link to="/history">History</Link>
      </nav>
      <AppRoutes />
    </>
  )
}