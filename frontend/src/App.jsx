import { Routes, Route } from 'react-router-dom'
import LoginPage from './pages/LoginPage'
import RegisterPage from './pages/RegisterPage'
import DashboardLayout from './components/DashboardLayout'
import OrderPage from './pages/OrderPage'
import ServicesPage from './pages/ServicesPage'
import ProtectedRoute from './components/ProtectedRoute'

function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      
      <Route 
        path="/" 
        element={
          <ProtectedRoute>
            <DashboardLayout />
          </ProtectedRoute>
        }
      >
        <Route index element={<OrderPage />} /> 
        <Route path="order" element={<OrderPage />} />
        <Route path="services" element={<ServicesPage />} />
      </Route>
    </Routes>
  )
}
export default App
