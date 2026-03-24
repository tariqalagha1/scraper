import React from 'react';
import { Link } from 'react-router-dom';
import Box from '@mui/material/Box';
import Card from '@mui/material/Card';
import CardContent from '@mui/material/CardContent';
import Chip from '@mui/material/Chip';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import Button from '@mui/material/Button';
import HistoryRoundedIcon from '@mui/icons-material/HistoryRounded';
import OpenInNewRoundedIcon from '@mui/icons-material/OpenInNewRounded';
import { formatDate, formatStatus, getStatusColor, truncateString } from '../utils/helpers';

const RecentRunsCard = ({ jobs = [], latestRunsByJob = {} }) => {
  const recentItems = jobs
    .map((job) => ({
      job,
      run: latestRunsByJob[job.id] || null,
    }))
    .sort((left, right) => {
      const leftDate = new Date(left.run?.created_at || left.job.created_at || 0).getTime();
      const rightDate = new Date(right.run?.created_at || right.job.created_at || 0).getTime();
      return rightDate - leftDate;
    })
    .slice(0, 5);

  return (
    <Card sx={{ borderRadius: 4, height: '100%', bgcolor: '#132238', border: '1px solid rgba(255,255,255,0.10)', boxShadow: 'none' }}>
      <CardContent>
        <Stack spacing={1.5}>
          <Stack direction="row" spacing={1} alignItems="center">
            <HistoryRoundedIcon sx={{ color: '#1FD3FF' }} />
            <Typography variant="h6" sx={{ color: '#E8F3FF' }}>Recent Runs</Typography>
          </Stack>
          <Typography variant="body2" color="text.secondary" sx={{ color: '#A6B7CC' }}>
            Open a workspace to follow progress, results, and exports.
          </Typography>

          {recentItems.length === 0 ? (
            <Typography variant="body2" color="text.secondary" sx={{ color: '#A6B7CC' }}>
              No runs yet. Create your first request above.
            </Typography>
          ) : (
            recentItems.map(({ job, run }) => (
              <Card key={job.id} variant="outlined" sx={{ borderRadius: 3, bgcolor: '#050A14', borderColor: 'rgba(255,255,255,0.10)' }}>
                <CardContent sx={{ '&:last-child': { pb: 2 } }}>
                  <Stack
                    direction={{ xs: 'column', md: 'row' }}
                    spacing={1.5}
                    justifyContent="space-between"
                    alignItems={{ xs: 'flex-start', md: 'center' }}
                  >
                    <Box>
                      <Typography variant="subtitle2" sx={{ color: '#E8F3FF' }}>
                        {truncateString(job.url, 70)}
                      </Typography>
                      <Box sx={{ mt: 1, display: 'flex', gap: 1, flexWrap: 'wrap' }}>
                        <Chip label={job.scrape_type} size="small" variant="outlined" sx={{ color: '#E8F3FF', borderColor: 'rgba(255,255,255,0.12)' }} />
                        {run ? (
                          <Chip
                            label={`${formatStatus(run.status)} ${run.progress ?? 0}%`}
                            size="small"
                            color={getStatusColor(run.status)}
                          />
                        ) : (
                          <Chip label="No run yet" size="small" variant="outlined" />
                        )}
                      </Box>
                      <Typography variant="caption" color="text.secondary" sx={{ mt: 1, display: 'block', color: '#A6B7CC' }}>
                        {run ? `Updated ${formatDate(run.created_at)}` : `Created ${formatDate(job.created_at)}`}
                      </Typography>
                    </Box>

                    <Button component={Link} to={`/jobs/${job.id}`} variant="outlined" endIcon={<OpenInNewRoundedIcon />} sx={{ textTransform: 'none', whiteSpace: 'nowrap', borderRadius: 3, borderColor: 'rgba(255,255,255,0.12)', color: '#E8F3FF' }}>
                      Open Workspace
                    </Button>
                  </Stack>
                </CardContent>
              </Card>
            ))
          )}
        </Stack>
      </CardContent>
    </Card>
  );
};

export default RecentRunsCard;
