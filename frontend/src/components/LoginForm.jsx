/**
 * Login form component for target site credentials.
 */
import React from 'react';
import Box from '@mui/material/Box';
import TextField from '@mui/material/TextField';
import Typography from '@mui/material/Typography';
import FormControlLabel from '@mui/material/FormControlLabel';
import Checkbox from '@mui/material/Checkbox';

const LoginForm = ({ credentials, onChange, requiresLogin, onRequiresLoginChange }) => {
  const handleChange = (field) => (e) => {
    onChange({ ...credentials, [field]: e.target.value });
  };

  return (
    <Box>
      <Typography variant="h6" gutterBottom>
        Target Site Login (Optional)
      </Typography>
      <FormControlLabel
        control={
          <Checkbox
            checked={requiresLogin}
            onChange={(e) => onRequiresLoginChange(e.target.checked)}
          />
        }
        label="Site requires login"
      />
      {requiresLogin && (
        <Box sx={{ mt: 2 }}>
          <TextField
            fullWidth
            label="Login URL"
            value={credentials.loginUrl || ''}
            onChange={handleChange('loginUrl')}
            placeholder="https://example.com/login"
            sx={{ mb: 2 }}
          />
          <TextField
            fullWidth
            label="Username / Email"
            value={credentials.username || ''}
            onChange={handleChange('username')}
            sx={{ mb: 2 }}
          />
          <TextField
            fullWidth
            type="password"
            label="Password"
            value={credentials.password || ''}
            onChange={handleChange('password')}
          />
        </Box>
      )}
    </Box>
  );
};

export default LoginForm;
