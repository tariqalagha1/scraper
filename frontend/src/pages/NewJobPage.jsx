/**
 * New job page with step-by-step wizard.
 */
import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import Box from '@mui/material/Box';
import Typography from '@mui/material/Typography';
import TextField from '@mui/material/TextField';
import Alert from '@mui/material/Alert';
import StepWizard from '../components/StepWizard';
import DataTypeSelector from '../components/DataTypeSelector';
import LoginForm from '../components/LoginForm';
import api from '../services/api';

const NewJobPage = () => {
  const navigate = useNavigate();
  const [url, setUrl] = useState('');
  const [scrapeType, setScrapeType] = useState('general');
  const [requiresLogin, setRequiresLogin] = useState(false);
  const [credentials, setCredentials] = useState({});
  const [error, setError] = useState('');

  const handleSubmit = async () => {
    try {
      const createdJob = await api.createJob({
        url,
        login_url: requiresLogin ? credentials.loginUrl || null : null,
        login_username: requiresLogin ? credentials.username || null : null,
        login_password: requiresLogin ? credentials.password || null : null,
        scrape_type: scrapeType,
      });
      navigate(`/jobs/${createdJob.id}`);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to create job');
    }
  };

  return (
    <Box>
      <Typography variant="h4" gutterBottom>Create New Scraping Job</Typography>
      {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
      <StepWizard onSubmit={handleSubmit}>
        {/* Step 1: Enter URL */}
        <Box>
          <Typography variant="h6" gutterBottom>Enter Target URL</Typography>
          <TextField
            fullWidth
            label="URL to scrape"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="https://example.com"
          />
        </Box>

        {/* Step 2: Select Data Type */}
        <DataTypeSelector value={scrapeType} onChange={setScrapeType} />

        {/* Step 3: Configure Options */}
        <LoginForm
          credentials={credentials}
          onChange={setCredentials}
          requiresLogin={requiresLogin}
          onRequiresLoginChange={setRequiresLogin}
        />

        {/* Step 4: Review */}
        <Box>
          <Typography variant="h6" gutterBottom>Review Your Job</Typography>
          <Typography><strong>URL:</strong> {url}</Typography>
          <Typography><strong>Data Type:</strong> {scrapeType}</Typography>
          <Typography><strong>Requires Login:</strong> {requiresLogin ? 'Yes' : 'No'}</Typography>
        </Box>
      </StepWizard>
    </Box>
  );
};

export default NewJobPage;
