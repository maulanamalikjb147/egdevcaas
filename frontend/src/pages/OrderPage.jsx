import React, { useState, useEffect } from 'react';
import { api } from '../api';
import './OrderPage.css'; 

const OrderPage = () => {
  // --- TAMBAHKAN STATE BARU ---
  const [regions, setRegions] = useState([]);
  const [selectedRegionId, setSelectedRegionId] = useState('');
  
  const [packageSize, setPackageSize] = useState('small');
  const [domain, setDomain] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [notification, setNotification] = useState({ message: '', isError: false });

  const packageOptions = [
    { value: 'small', label: 'Small (250m CPU, 256Mi)' },
    { value: 'medium', label: 'Medium (500m CPU, 512Mi)' },
    { value: 'large', label: 'Large (1 CPU, 1Gi)' },
  ];

  // --- TAMBAHKAN FETCH REGIONS ---
  useEffect(() => {
    const fetchRegions = async () => {
      try {
        const response = await api.get('/regions');
        setRegions(response.data);
        // Set default region ke yg pertama jika ada
        if (response.data.length > 0) {
          setSelectedRegionId(response.data[0].id);
        }
      } catch (error) {
        setNotification({ message: 'Failed to load regions', isError: true });
      }
    };
    fetchRegions();
  }, []); // [] = jalankan sekali saat load

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsLoading(true);
    setNotification({ message: '', isError: false });

    // --- MODIFIKASI PAYLOAD ---
    const payload = {
      package: packageSize,
      domain: domain,
      region_id: parseInt(selectedRegionId), // Kirim ID region
    };

    try {
      const response = await api.post('/services', payload);
      setNotification({ message: `Service ${response.data.domain} is provisioning!`, isError: false });
      setDomain('');
    } catch (error) {
      setNotification({ message: error.response?.data?.detail || 'Failed to provision', isError: true });
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="page-container">
      <h2>🚀 Provision New WordPress</h2>
      <div className="card">
        <p>Start a new WordPress site (includes MySQL) in seconds.</p>
        
        <form onSubmit={handleSubmit}>
        
          {/* --- TAMBAHKAN FORM GROUP BARU INI --- */}
          <div className="form-group">
            <label htmlFor="create-region">Country / Region</label>
            <select
              id="create-region"
              value={selectedRegionId}
              onChange={(e) => setSelectedRegionId(e.target.value)}
              disabled={regions.length === 0}
            >
              {regions.length === 0 ? (
                <option>Loading regions...</option>
              ) : (
                regions.map(region => (
                  <option key={region.id} value={region.id}>
                    {region.flag_emoji} {region.name} ({region.code})
                  </option>
                ))
              )}
            </select>
          </div>

          <div className="form-group">
            <label htmlFor="create-package">Package</label>
            <select
              id="create-package"
              value={packageSize}
              onChange={(e) => setPackageSize(e.target.value)}
            >
              {packageOptions.map(opt => (
                <option key={opt.value} value={opt.value}>{opt.label}</option>
              ))}
            </select>
          </div>
          
          <div className="form-group">
            <label htmlFor="create-domain">Full Domain</label>
            <input
              type="text"
              id="create-domain"
              value={domain}
              onChange={(e) => setDomain(e.target.value.toLowerCase())}
              placeholder="my-new-blog.com"
              required
            />
            <small>Akan di-deploy ke: {domain || '...'}</small>
          </div>
          
          <button type="submit" disabled={isLoading || !domain || !selectedRegionId}>
            {isLoading ? 'Provisioning...' : 'Provision Now'}
          </button>
        </form>
        
        {notification.message && (
          <div className={`notification ${notification.isError ? 'error' : 'success'}`}>
            {notification.message}
          </div>
        )}
      </div>
    </div>
  );
};

export default OrderPage;
