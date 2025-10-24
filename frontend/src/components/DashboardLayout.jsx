import React from 'react';
import { Link, Outlet, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import './DashboardLayout.css'; 

const DashboardLayout = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <div className="dashboard-layout">
      <nav className="sidebar">
        <h1 className="sidebar-logo">CaaS</h1>
        <ul className="sidebar-nav">
          <li><Link to="/order">Order Service</Link></li>
          <li><Link to="/services">My Services</Link></li>
        </ul>
        <div className="sidebar-footer">
          <p>Welcome, {user?.username}</p>
          <button onClick={handleLogout} className="logout-button">
            Logout
          </button>
        </div>
      </nav>
      <main className="main-content">
        <Outlet /> {/* Ini akan me-render OrderPage atau ServicesPage */}
      </main>
    </div>
  );
};
export default DashboardLayout;
