import { Box, Typography } from "@mui/material";
import { FC } from "react";

interface PanOverlayProps {
  visible?: boolean;
}

const PanOverlay: FC<PanOverlayProps> = ({ visible = true }) => {
  if (!visible) return null;

  const cornerStyle = (pos: string) => {
    const base = {
      position: 'absolute' as const,
      width: 24,
      height: 24,
    };
    const color = '#531d1d';
    const bw = '4px solid ' + color;
    if (pos === 'tl') return { ...base, top: -3, left: -3, borderTop: bw, borderLeft: bw, borderTopLeftRadius: 6 };
    if (pos === 'tr') return { ...base, top: -3, right: -3, borderTop: bw, borderRight: bw, borderTopRightRadius: 6 };
    if (pos === 'bl') return { ...base, bottom: -3, left: -3, borderBottom: bw, borderLeft: bw, borderBottomLeftRadius: 6 };
    return { ...base, bottom: -3, right: -3, borderBottom: bw, borderRight: bw, borderBottomRightRadius: 6 };
  };

  return (
    <Box
      sx={{
        position: 'absolute',
        top: 15,
        left: 0,
        width: '100%',
        height: '100%',
        pointerEvents: 'none',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        zIndex: 25,
      }}
    >
      {/* Single overlay with cutout using box-shadow */}
      <Box
        sx={{
          width: '45%',
          aspectRatio: '1.6 / 1',
          maxWidth: 500,
          borderRadius: '8px',
          position: 'relative',
          zIndex: 26,
          backgroundColor: 'transparent',
          // This single box-shadow creates the entire dark overlay around the cutout
          boxShadow: '0 0 0 9999px rgba(0, 0, 0, 0.65)',
          border: '3px solid rgba(255,255,255,0.85)',
        }}
      >
        <Box sx={cornerStyle('tl')} />
        <Box sx={cornerStyle('tr')} />
        <Box sx={cornerStyle('bl')} />
        <Box sx={cornerStyle('br')} />
      </Box>

      <Typography
        variant="body1"
        sx={{
          color: '#fff',
          mt: 2,
          bgcolor: 'rgba(0,0,0,0.6)',
          px: 2,
          py: 0.5,
          borderRadius: 1,
          fontWeight: 500,
          fontSize: '0.95rem',
          position: 'relative',
          zIndex: 27,
        }}
      >
        Place PAN Card Here
      </Typography>
    </Box>
  );
};

export default PanOverlay;