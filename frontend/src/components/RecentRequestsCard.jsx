import React from 'react';
import Card from '@mui/material/Card';
import CardContent from '@mui/material/CardContent';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import Button from '@mui/material/Button';
import HistoryEduRoundedIcon from '@mui/icons-material/HistoryEduRounded';

const RecentRequestsCard = ({ requests = [], onReuse }) => (
  <Card sx={{ borderRadius: 4, height: '100%', bgcolor: '#132238', border: '1px solid rgba(255,255,255,0.10)', boxShadow: 'none' }}>
    <CardContent>
      <Stack spacing={1.5}>
        <Stack direction="row" spacing={1} alignItems="center">
          <HistoryEduRoundedIcon sx={{ color: '#1FD3FF' }} />
          <Typography variant="h6" sx={{ color: '#E8F3FF' }}>Recent Requests</Typography>
        </Stack>
        <Typography variant="body2" color="text.secondary" sx={{ color: '#A6B7CC' }}>
          Reuse a past request to save time.
        </Typography>

        {requests.length === 0 ? (
          <Typography variant="body2" color="text.secondary" sx={{ color: '#A6B7CC' }}>
            Your recent AI requests will appear here.
          </Typography>
        ) : (
          requests.map((item, index) => (
            <Button
              key={`${item.url}-${index}`}
              variant="outlined"
              sx={{ justifyContent: 'flex-start', textAlign: 'left', borderRadius: 3, py: 1.5, textTransform: 'none', borderColor: 'rgba(255,255,255,0.10)', bgcolor: '#050A14', color: '#E8F3FF' }}
              onClick={() => onReuse(item)}
            >
              <Stack spacing={0.5} sx={{ alignItems: 'flex-start' }}>
                <Typography variant="subtitle2">{item.title || item.prompt}</Typography>
                <Typography variant="caption" color="text.secondary" sx={{ color: '#A6B7CC' }}>
                  {item.url}
                </Typography>
              </Stack>
            </Button>
          ))
        )}
      </Stack>
    </CardContent>
  </Card>
);

export default RecentRequestsCard;
