/**
 * Data type selector component.
 * Allows user to select: general, pdf, word, excel, images, videos, structured
 */
import React from 'react';
import Box from '@mui/material/Box';
import FormControl from '@mui/material/FormControl';
import FormLabel from '@mui/material/FormLabel';
import RadioGroup from '@mui/material/RadioGroup';
import FormControlLabel from '@mui/material/FormControlLabel';
import Radio from '@mui/material/Radio';
import Typography from '@mui/material/Typography';

const dataTypes = [
  { value: 'general', label: 'General', description: 'Extract general web content' },
  { value: 'pdf', label: 'PDF Documents', description: 'Extract and download PDF files' },
  { value: 'word', label: 'Word Documents', description: 'Extract and download Word files' },
  { value: 'excel', label: 'Excel Spreadsheets', description: 'Extract and download Excel files' },
  { value: 'images', label: 'Images', description: 'Extract and download images' },
  { value: 'videos', label: 'Videos', description: 'Extract and download videos' },
  { value: 'structured', label: 'Structured Data', description: 'Extract tables, lists, JSON-LD' },
];

const DataTypeSelector = ({ value, onChange }) => {
  return (
    <FormControl component="fieldset">
      <FormLabel component="legend">Select Data Type to Extract</FormLabel>
      <RadioGroup value={value} onChange={(e) => onChange(e.target.value)}>
        {dataTypes.map((type) => (
          <Box key={type.value} sx={{ mb: 1 }}>
            <FormControlLabel
              value={type.value}
              control={<Radio />}
              label={
                <Box>
                  <Typography variant="body1">{type.label}</Typography>
                  <Typography variant="caption" color="text.secondary">
                    {type.description}
                  </Typography>
                </Box>
              }
            />
          </Box>
        ))}
      </RadioGroup>
    </FormControl>
  );
};

export default DataTypeSelector;
