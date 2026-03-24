import React, { useMemo, useState } from 'react';
import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Card from '@mui/material/Card';
import CardContent from '@mui/material/CardContent';
import Chip from '@mui/material/Chip';
import Stack from '@mui/material/Stack';
import TextField from '@mui/material/TextField';
import Typography from '@mui/material/Typography';
import AutoAwesomeIcon from '@mui/icons-material/AutoAwesome';
import PlayArrowRoundedIcon from '@mui/icons-material/PlayArrowRounded';
import TravelExploreRoundedIcon from '@mui/icons-material/TravelExploreRounded';
import { interpretCommand } from '../assistant/orchestrator';

const AICommandPanel = ({ initialUrl = '', initialPrompt = '', onStart }) => {
  const [url, setUrl] = useState(initialUrl);
  const [prompt, setPrompt] = useState(initialPrompt);
  const [error, setError] = useState('');

  const preview = useMemo(() => interpretCommand({ url, prompt }), [url, prompt]);

  const handleStart = () => {
    if (!url.trim()) {
      setError('Please enter a website URL first.');
      return;
    }

    setError('');
    onStart(preview, prompt);
  };

  return (
    <Card
      sx={{
        borderRadius: 4,
        boxShadow: 'none',
        overflow: 'hidden',
        bgcolor: 'transparent',
        border: '1px solid rgba(255,255,255,0.10)',
      }}
    >
      <CardContent sx={{ p: { xs: 3, md: 4 } }}>
        <Stack spacing={2.5}>
          <Box>
            <Stack direction="row" spacing={1.25} alignItems="center">
              <AutoAwesomeIcon sx={{ color: '#1FD3FF' }} />
              <Typography variant="h4" gutterBottom sx={{ color: '#E8F3FF', mb: 0 }}>
                Tell Smart Scraper what you need
              </Typography>
            </Stack>
            <Typography color="text.secondary" sx={{ color: '#A6B7CC', mt: 1 }}>
              Use plain English, like asking an assistant for help.
            </Typography>
            <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap sx={{ mt: 1.5 }}>
              <Chip label="Find prices" size="small" variant="outlined" sx={{ color: '#E8F3FF', borderColor: 'rgba(255,255,255,0.12)' }} />
              <Chip label="Collect PDFs" size="small" variant="outlined" sx={{ color: '#E8F3FF', borderColor: 'rgba(255,255,255,0.12)' }} />
              <Chip label="Track product pages" size="small" variant="outlined" sx={{ color: '#E8F3FF', borderColor: 'rgba(255,255,255,0.12)' }} />
            </Stack>
          </Box>

          {error && <Alert severity="error" sx={{ borderRadius: 3 }}>{error}</Alert>}

          <TextField
            label="Website URL"
            placeholder="https://example.com"
            value={url}
            onChange={(event) => setUrl(event.target.value)}
            fullWidth
            InputProps={{
              startAdornment: <TravelExploreRoundedIcon sx={{ color: '#A6B7CC', mr: 1 }} />,
            }}
            sx={{
              '& .MuiOutlinedInput-root': {
                borderRadius: 3,
                bgcolor: '#050A14',
                color: '#E8F3FF',
              },
              '& .MuiOutlinedInput-notchedOutline': { borderColor: 'rgba(255,255,255,0.10)' },
              '& .MuiInputLabel-root': { color: '#A6B7CC' },
            }}
          />

          <TextField
            label="What do you want to find?"
            placeholder="Get all product prices from this website"
            value={prompt}
            onChange={(event) => setPrompt(event.target.value)}
            multiline
            minRows={3}
            fullWidth
            sx={{
              '& .MuiOutlinedInput-root': {
                borderRadius: 3,
                bgcolor: '#050A14',
                color: '#E8F3FF',
              },
              '& .MuiOutlinedInput-notchedOutline': { borderColor: 'rgba(255,255,255,0.10)' },
              '& .MuiInputLabel-root': { color: '#A6B7CC' },
            }}
          />

          <Box sx={{ p: 2.5, borderRadius: 3, bgcolor: '#050A14', border: '1px solid rgba(255,255,255,0.10)' }}>
            <Stack spacing={1.5}>
              <Typography variant="subtitle2" sx={{ color: '#E8F3FF' }}>Preview before we start</Typography>
              <Chip
                label={`Detected type: ${preview.scrape_type}`}
                color="primary"
                variant="outlined"
                sx={{ width: 'fit-content', color: '#1FD3FF', borderColor: 'rgba(31,211,255,0.30)' }}
              />
              <Typography variant="body2" sx={{ color: '#A6B7CC' }}>URL: {preview.url || 'Not set yet'}</Typography>
              <Typography variant="body2" sx={{ color: '#A6B7CC' }}>{preview.explanation}</Typography>
            </Stack>
          </Box>

          <Button
            variant="contained"
            size="large"
            onClick={handleStart}
            startIcon={<PlayArrowRoundedIcon />}
            sx={{
              alignSelf: { xs: 'stretch', sm: 'flex-start' },
              px: 4,
              borderRadius: 3,
              bgcolor: '#1FD3FF',
              color: '#050A14',
              boxShadow: 'none',
              '&:hover': { bgcolor: '#49ddff', boxShadow: 'none' },
            }}
          >
            Start Run
          </Button>
        </Stack>
      </CardContent>
    </Card>
  );
};


export default AICommandPanel;
