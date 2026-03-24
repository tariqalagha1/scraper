import React, { useMemo, useState } from 'react';
import Box from '@mui/material/Box';
import Card from '@mui/material/Card';
import CardContent from '@mui/material/CardContent';
import Chip from '@mui/material/Chip';
import Grid from '@mui/material/Grid';
import Stack from '@mui/material/Stack';
import TextField from '@mui/material/TextField';
import Typography from '@mui/material/Typography';
import InsightsRoundedIcon from '@mui/icons-material/InsightsRounded';
import PreviewRoundedIcon from '@mui/icons-material/PreviewRounded';
import ResultsTable from './ResultsTable';
import {
  buildResultFieldSummary,
  buildResultHighlights,
  buildResultSummary,
} from '../assistant/orchestrator';

const ResultsWorkbench = ({ results }) => {
  const [query, setQuery] = useState('');

  const normalizedResults = useMemo(
    () =>
      (results || []).map((item, index) => ({
        id: item?.id || `result-${index + 1}`,
        data_type: item?.data_type || 'record',
        data_json: item?.data_json && typeof item.data_json === 'object' ? item.data_json : item || {},
      })),
    [results]
  );

  const filteredResults = useMemo(() => {
    if (!query.trim()) return normalizedResults;
    return normalizedResults.filter((item) =>
      JSON.stringify(item.data_json || {}).toLowerCase().includes(query.toLowerCase())
    );
  }, [normalizedResults, query]);

  const previewItem = filteredResults[0] || null;
  const keyFields = buildResultHighlights(filteredResults);
  const summary = buildResultSummary(filteredResults);
  const fieldSummary = buildResultFieldSummary(filteredResults);
  const totalCount = normalizedResults.length || 0;

  return (
    <Stack spacing={2}>
      <Card sx={{ borderRadius: 4, bgcolor: '#132238', border: '1px solid rgba(255,255,255,0.10)', boxShadow: 'none' }}>
        <CardContent>
          <Stack spacing={2}>
            <Stack direction="row" spacing={1} alignItems="center">
              <InsightsRoundedIcon sx={{ color: '#1FD3FF' }} />
              <Typography variant="h6" sx={{ color: '#E8F3FF' }}>Results summary</Typography>
            </Stack>
            <Typography color="text.secondary" sx={{ color: '#A6B7CC' }}>{summary}</Typography>
            <Typography variant="body2" color="text.secondary" sx={{ color: '#A6B7CC' }}>
              {fieldSummary}
            </Typography>
            <TextField
              fullWidth
              label="Search results"
              placeholder="Search by name, price, availability..."
              value={query}
              onChange={(event) => setQuery(event.target.value)}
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
            {query.trim() && (
              <Typography variant="body2" color="text.secondary" sx={{ color: '#A6B7CC' }}>
                Showing {filteredResults.length} of {totalCount} result{totalCount === 1 ? '' : 's'} for "{query}".
              </Typography>
            )}
          </Stack>
        </CardContent>
      </Card>

      <Grid container spacing={2}>
        <Grid item xs={12} lg={8}>
          <ResultsTable results={filteredResults} />
        </Grid>
        <Grid item xs={12} lg={4}>
          <Card sx={{ borderRadius: 4, bgcolor: '#132238', border: '1px solid rgba(255,255,255,0.10)', boxShadow: 'none' }}>
            <CardContent>
              <Stack spacing={2}>
                <Stack direction="row" spacing={1} alignItems="center">
                  <PreviewRoundedIcon sx={{ color: '#1FD3FF' }} />
                  <Typography variant="h6" sx={{ color: '#E8F3FF' }}>Preview</Typography>
                </Stack>
                {previewItem ? (
                  <>
                    {keyFields.name && <Chip label={`Name: ${keyFields.name}`} sx={{ color: '#E8F3FF', borderColor: 'rgba(255,255,255,0.12)' }} variant="outlined" />}
                    {keyFields.price && <Chip label={`Price: ${keyFields.price}`} sx={{ color: '#30E0A1', borderColor: 'rgba(48,224,161,0.30)' }} variant="outlined" />}
                    {keyFields.availability && <Chip label={`Availability: ${keyFields.availability}`} sx={{ color: '#1FD3FF', borderColor: 'rgba(31,211,255,0.30)' }} variant="outlined" />}
                    <Typography variant="body2" color="text.secondary" sx={{ color: '#A6B7CC' }}>
                      This is the first matching item from your current results view.
                    </Typography>
                    <Box
                      sx={{
                        p: 2,
                        borderRadius: 2,
                        bgcolor: '#050A14',
                        border: '1px solid rgba(255,255,255,0.10)',
                        maxHeight: 320,
                        overflow: 'auto',
                        color: '#E8F3FF',
                      }}
                    >
                      <pre style={{ margin: 0, whiteSpace: 'pre-wrap' }}>
                        {JSON.stringify(previewItem.data_json || {}, null, 2)}
                      </pre>
                    </Box>
                  </>
                ) : (
                  <Typography color="text.secondary" sx={{ color: '#A6B7CC' }}>
                    {totalCount === 0
                      ? 'No results are available yet. Once the run finds data, a preview will appear here.'
                      : 'No items match your current search. Try a broader search term.'}
                  </Typography>
                )}
              </Stack>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Stack>
  );
};


export default ResultsWorkbench;
