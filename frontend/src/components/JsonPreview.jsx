import React from 'react';

const JsonPreview = ({ data }) => (
  <pre className="overflow-x-auto rounded-[28px] border border-white/10 bg-[#06101D] p-6 text-xs leading-6 text-[#8EE7FF] shadow-sm sm:text-sm">
    {JSON.stringify(data, null, 2)}
  </pre>
);

export default JsonPreview;
