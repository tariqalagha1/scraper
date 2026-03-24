/**
 * Authentication landing page for login and registration.
 */
import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Card from '@mui/material/Card';
import CardContent from '@mui/material/CardContent';
import Stack from '@mui/material/Stack';
import TextField from '@mui/material/TextField';
import ToggleButton from '@mui/material/ToggleButton';
import ToggleButtonGroup from '@mui/material/ToggleButtonGroup';
import Typography from '@mui/material/Typography';
import { useAuth } from '../context/AuthContext';

const LoginPage = () => {
  const navigate = useNavigate();
  const { login, register } = useAuth();
  const [mode, setMode] = useState('login');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const isRegisterMode = mode === 'register';

  const handleModeChange = (_event, value) => {
    if (!value) {
      return;
    }

    setMode(value);
    setError('');
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError('');

    if (isRegisterMode && password !== confirmPassword) {
      setError('Passwords do not match.');
      return;
    }

    setLoading(true);

    try {
      const result = isRegisterMode
        ? await register({ email, password })
        : await login(email, password);

      if (!result.success) {
        setError(result.error || (isRegisterMode ? 'Registration failed' : 'Login failed'));
        return;
      }

      navigate('/dashboard');
    } catch (err) {
      setError(err.response?.data?.detail || (isRegisterMode ? 'Registration failed' : 'Login failed'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <Box sx={{ display: 'flex', justifyContent: 'center', mt: { xs: 4, md: 8 } }}>
      <Card sx={{ maxWidth: 460, width: '100%', borderRadius: 4 }}>
        <CardContent sx={{ p: { xs: 3, md: 4 } }}>
          <Stack spacing={3}>
            <Box>
              <Typography variant="h4" component="h1" gutterBottom>
                {isRegisterMode ? 'Create your account' : 'Welcome back'}
              </Typography>
              <Typography color="text.secondary">
                {isRegisterMode
                  ? 'Create an account to start asking Smart Scraper for data in plain English.'
                  : 'Sign in to continue to your Smart Scraper workspace.'}
              </Typography>
            </Box>

            <ToggleButtonGroup
              value={mode}
              exclusive
              onChange={handleModeChange}
              fullWidth
              color="primary"
            >
              <ToggleButton value="login">Login</ToggleButton>
              <ToggleButton value="register">Create account</ToggleButton>
            </ToggleButtonGroup>

            {error && <Alert severity="error">{error}</Alert>}

            <form onSubmit={handleSubmit}>
              <TextField
                fullWidth
                label="Email"
                type="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                margin="normal"
                required
              />
              <TextField
                fullWidth
                label="Password"
                type="password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                margin="normal"
                required
              />
              {isRegisterMode && (
                <TextField
                  fullWidth
                  label="Confirm password"
                  type="password"
                  value={confirmPassword}
                  onChange={(event) => setConfirmPassword(event.target.value)}
                  margin="normal"
                  required
                />
              )}
              <Button
                type="submit"
                variant="contained"
                fullWidth
                sx={{ mt: 2 }}
                disabled={loading}
              >
                {loading
                  ? (isRegisterMode ? 'Creating account...' : 'Logging in...')
                  : (isRegisterMode ? 'Create account' : 'Login')}
              </Button>
            </form>
          </Stack>
        </CardContent>
      </Card>
    </Box>
  );
};

export default LoginPage;
