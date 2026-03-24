import React from 'react';
import Grid from '@mui/material/Grid';
import Card from '@mui/material/Card';
import CardContent from '@mui/material/CardContent';
import Chip from '@mui/material/Chip';
import Typography from '@mui/material/Typography';
import AutoGraphRoundedIcon from '@mui/icons-material/AutoGraphRounded';
import Inventory2OutlinedIcon from '@mui/icons-material/Inventory2Outlined';
import PlayCircleOutlineRoundedIcon from '@mui/icons-material/PlayCircleOutlineRounded';
import WorkspacePremiumRoundedIcon from '@mui/icons-material/WorkspacePremiumRounded';

const QuickStatusCards = ({ jobs = [], runs = [], accountSummary = null }) => {
  const completedRuns = runs.filter((run) => run.status === 'completed').length;
  const failedRuns = runs.filter((run) => run.status === 'failed').length;
  const recentSignal = failedRuns > 0 && failedRuns >= completedRuns ? 'Needs attention' : 'Mostly healthy';

  const cards = [
    {
      label: 'Total Jobs',
      value: jobs.length,
      help: 'Saved scraping requests',
      icon: <Inventory2OutlinedIcon sx={{ color: '#1FD3FF' }} />,
    },
    {
      label: 'Total Runs',
      value: accountSummary?.usage?.total_runs ?? runs.length,
      help: 'Runs across your workspace',
      icon: <PlayCircleOutlineRoundedIcon sx={{ color: '#1FD3FF' }} />,
    },
    {
      label: 'Plan',
      value: accountSummary?.plan?.plan?.toUpperCase() || 'FREE',
      help: 'Current subscription tier',
      icon: <WorkspacePremiumRoundedIcon sx={{ color: '#1FD3FF' }} />,
    },
    {
      label: 'Recent Signal',
      value: recentSignal,
      help: `${completedRuns} completed, ${failedRuns} failed`,
      icon: <AutoGraphRoundedIcon sx={{ color: '#1FD3FF' }} />,
    },
  ];

  return (
    <Grid container spacing={2}>
      {cards.map((card) => (
        <Grid item xs={12} sm={6} lg={3} key={card.label}>
          <Card sx={{ borderRadius: 4, height: '100%', bgcolor: '#132238', border: '1px solid rgba(255,255,255,0.10)', boxShadow: 'none' }}>
            <CardContent>
              {card.icon}
              <Typography variant="overline">{card.label}</Typography>
              <Typography variant="h5" sx={{ mt: 0.5, color: '#E8F3FF' }}>
                {card.value}
              </Typography>
              {card.label === 'Recent Signal' && (
                <Chip
                  label={card.value}
                  size="small"
                  color={card.value === 'Mostly healthy' ? 'success' : 'warning'}
                  sx={{ mt: 1 }}
                />
              )}
              <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5, color: '#A6B7CC' }}>
                {card.help}
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      ))}
    </Grid>
  );
};

export default QuickStatusCards;
