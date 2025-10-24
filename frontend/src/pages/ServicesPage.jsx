// frontend/src/pages/ServicesPage.jsx
import React, { useState, useEffect } from 'react';
import { api } from '../api';
import './ServicesPage.css'; 

// Opsi paket (untuk modal edit)
const packageOptions = [
  { value: 'small', label: 'Small (250m CPU, 256Mi)' },
  { value: 'medium', label: 'Medium (500m CPU, 512Mi)' },
  { value: 'large', label: 'Large (1 CPU, 1Gi)' },
];

// Komponen Modal Universal
const Modal = ({ children, onClose }) => (
  <div className="modal-overlay" onClick={onClose}>
    <div className="modal-content card" onClick={(e) => e.stopPropagation()}>
      <button className="modal-close-button" onClick={onClose}>&times;</button>
      {children}
    </div>
  </div>
);

// Komponen utama halaman
const ServicesPage = () => {
  const [services, setServices] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  
  // State untuk 5 modal
  const [modal, setModal] = useState(null); // 'details', 'editPackage', 'editDomain', 'delete'
  const [selectedService, setSelectedService] = useState(null);
  
  // State untuk data modal
  const [detailsData, setDetailsData] = useState(null);
  const [copyNotify, setCopyNotify] = useState('');

  // State untuk form
  const [newPackage, setNewPackage] = useState('small');
  const [newDomain, setNewDomain] = useState('');
  
  // State loading
  const [isModalLoading, setIsModalLoading] = useState(false);
  const [modalNotification, setModalNotification] = useState({ message: '', isError: false });

  // Fungsi ambil data
  const fetchServices = async () => {
    try {
      setLoading(true);
      setError('');
      const response = await api.get('/services');
      setServices(response.data);
    } catch (err) {
      setError('Failed to fetch services.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchServices();
  }, []);

  // --- Helpers Pembuka Modal ---
  const openModal = (modalType, service) => {
    setModal(modalType);
    setSelectedService(service);
    setModalNotification({ message: '', isError: false });
    setIsModalLoading(false);
    
    // Set state awal untuk form
    if (modalType === 'editPackage') setNewPackage(service.package);
    if (modalType === 'editDomain') setNewDomain(service.domain);
    if (modalType === 'details') {
      setDetailsData(null); // Kosongkan, lalu fetch
      fetchDetails(service.domain);
    }
  };

  const closeModal = () => {
    setModal(null);
    setSelectedService(null);
  };

  // --- Handlers Aksi ---

  // (DETAILS) Ambil detail & password
  const fetchDetails = async (domain) => {
    setIsModalLoading(true);
    try {
      const response = await api.get(`/services/${domain}/details`);
      setDetailsData(response.data);
    } catch (err) {
      setModalNotification({ message: err.response?.data?.detail || 'Failed to fetch details', isError: true });
    } finally {
      setIsModalLoading(false);
    }
  };

  // (DETAILS) Copy ke clipboard
  const handleCopy = (text) => {
    navigator.clipboard.writeText(text);
    setCopyNotify('Copied!');
    setTimeout(() => setCopyNotify(''), 2000);
  };

  // (UPDATE PACKAGE)
  const handlePackageUpdate = async (e) => {
    e.preventDefault();
    setIsModalLoading(true);
    setModalNotification({ message: '', isError: false });
    try {
      await api.put(`/services/${selectedService.domain}/package`, { package: newPackage });
      setModalNotification({ message: 'Package update started!', isError: false });
      await fetchServices(); // Refresh list
      setTimeout(closeModal, 2000);
    } catch (err) {
      setModalNotification({ message: err.response?.data?.detail || 'Failed to update package', isError: true });
    } finally {
      setIsModalLoading(false);
    }
  };

  // (UPDATE DOMAIN)
  const handleDomainUpdate = async (e) => {
    e.preventDefault();
    setIsModalLoading(true);
    setModalNotification({ message: '', isError: false });
    try {
      await api.put(`/services/${selectedService.domain}/domain`, { new_domain: newDomain });
      setModalNotification({ message: 'Domain update started! (This will cause downtime)', isError: false });
      await fetchServices(); // Refresh list
      setTimeout(closeModal, 2000);
    } catch (err) {
      setModalNotification({ message: err.response?.data?.detail || 'Failed to update domain', isError: true });
    } finally {
      setIsModalLoading(false);
    }
  };

  // (DELETE)
  const handleDelete = async () => {
    setIsModalLoading(true);
    setModalNotification({ message: '', isError: false });
    try {
      await api.delete(`/services/${selectedService.domain}`);
      setModalNotification({ message: 'Service deletion started!', isError: false });
      await fetchServices(); // Refresh list
      setTimeout(closeModal, 2000);
    } catch (err) {
      setModalNotification({ message: err.response?.data?.detail || 'Failed to delete', isError: true });
    } finally {
      setIsModalLoading(false);
    }
  };

  // --- Render ---
  if (loading) return <div>Loading services...</div>;
  if (error) return <div className="notification error">{error}</div>;

  return (
    <div className="page-container">
      <h2>My Services</h2>
      <div className="services-list">
        {services.length === 0 ? (
          <p>You have not provisioned any services yet.</p>
        ) : (
          services.map(service => (
            <div className="service-card" key={service.id}>
              <h3>{service.domain}</h3>
              {/* --- TAMBAHKAN INFO REGION --- */}
              <p className="service-card-region">
                {service.region?.flag_emoji} {service.region?.name}
              </p>
              <p>Package: <strong>{service.package}</strong></p>
              <div className="service-card-actions">
                <button onClick={() => openModal('details', service)} className="button-details">Details</button>
                <button onClick={() => openModal('editPackage', service)} className="button-edit">Edit Resources</button>
                <button onClick={() => openModal('editDomain', service)} className="button-edit-domain">Edit Domain</button>
                <button onClick={() => openModal('delete', service)} className="button-delete">Delete</button>
              </div>
            </div>
          ))
        )}
      </div>

      {/* --- MODALS --- */}

      {/* 1. Modal Details */}
      {modal === 'details' && selectedService && (
        <Modal onClose={closeModal}>
          <h2>Details: {selectedService.domain}</h2>
          {isModalLoading && <p>Loading credentials...</p>}
          {modalNotification.message && <div className={`notification ${modalNotification.isError ? 'error' : 'success'}`}>{modalNotification.message}</div>}
          {detailsData && (
            <div className="details-grid">
              <label>Domain:</label>        <span>{detailsData.domain}</span>
              {/* --- TAMBAHKAN INFO REGION --- */}
              <label>Region:</label>        <span>{detailsData.region?.flag_emoji} {detailsData.region?.name}</span>
              <label>Package:</label>       <span>{detailsData.package}</span>
              <label>DB Username:</label>   <span>{detailsData.db_username}</span>
              <label>DB Password:</label>
              <div className="password-field">
                <input type="password" value={detailsData.db_password} readOnly />
                <button onClick={() => handleCopy(detailsData.db_password)}>Copy</button>
                {copyNotify && <small className="copy-notify">{copyNotify}</small>}
              </div>
            </div>
          )}
        </Modal>
      )}

      {/* 2. Modal Edit Package */}
      {modal === 'editPackage' && selectedService && (
        <Modal onClose={closeModal}>
          <h2>Update Package: {selectedService.domain}</h2>
          <form onSubmit={handlePackageUpdate}>
            <div className="form-group">
              <label htmlFor="update-package">New Package (CPU/Mem)</label>
              <select id="update-package" value={newPackage} onChange={(e) => setNewPackage(e.target.value)}>
                {packageOptions.map(opt => <option key={opt.value} value={opt.value}>{opt.label}</option>)}
              </select>
            </div>
            {modalNotification.message && <div className={`notification ${modalNotification.isError ? 'error' : 'success'}`}>{modalNotification.message}</div>}
            <div className="modal-actions">
              <button type="submit" disabled={isModalLoading}>{isModalLoading ? 'Updating...' : 'Confirm Update'}</button>
              <button type="button" onClick={closeModal} className="button-secondary">Cancel</button>
            </div>
          </form>
        </Modal>
      )}

      {/* 3. Modal Edit Domain */}
      {modal === 'editDomain' && selectedService && (
        <Modal onClose={closeModal}>
          <h2>Update Domain: {selectedService.domain}</h2>
          <div className="notification error data-loss-warning">
            <strong>WARNING:</strong> Changing the domain is a destructive operation.
            It will delete your existing database and files. Your site will be reset to a fresh install.
          </div>
          <form onSubmit={handleDomainUpdate}>
            <div className="form-group">
              <label htmlFor="new-domain">New Domain</label>
              <input id="new-domain" type="text" value={newDomain} onChange={(e) => setNewDomain(e.target.value.toLowerCase())} required />
            </div>
            {modalNotification.message && <div className={`notification ${modalNotification.isError ? 'error' : 'success'}`}>{modalNotification.message}</div>}
            <div className="modal-actions">
              <button type="submit" className="button-delete" disabled={isModalLoading}>{isModalLoading ? 'Updating...' : 'I understand, Update Domain'}</button>
              <button type="button" onClick={closeModal} className="button-secondary">Cancel</button>
            </div>
          </form>
        </Modal>
      )}

      {/* 4. Modal Delete */}
      {modal === 'delete' && selectedService && (
        <Modal onClose={closeModal}>
          <h2>Delete Service</h2>
          <div className="notification error data-loss-warning">
            <strong>DANGER:</strong> Are you sure you want to delete <strong>{selectedService.domain}</strong>?
            This action is permanent and cannot be undone. All your data (database, files) will be deleted.
          </div>
          {modalNotification.message && <div className={`notification ${modalNotification.isError ? 'error' : 'success'}`}>{modalNotification.message}</div>}
          <div className="modal-actions">
            <button onClick={handleDelete} className="button-delete" disabled={isModalLoading}>
              {isModalLoading ? 'Deleting...' : 'Yes, Delete This Service'}
            </button>
            <button type="button" onClick={closeModal} className="button-secondary">
              Cancel
            </button>
          </div>
        </Modal>
      )}
    </div>
  );
};
export default ServicesPage;
