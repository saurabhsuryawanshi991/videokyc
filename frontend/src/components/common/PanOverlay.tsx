import { Box, Typography } from "@mui/material";
import { FC } from "react";

// Define the props interface
interface PanOverlayProps {
  visible?: boolean;
}

// Use FC<PanOverlayProps> to type the component
const PanOverlay: FC<PanOverlayProps> = ({ visible = true }) => {
  if (!visible) return null;

  const cornerStyle = (pos: string) => {
    const base = {
      position: 'absolute',
      width: 24,
      height: 24,
    };
    const color = '#531d1d';
    const bw = '4px solid ' + color;
    if (pos === 'tl') return { ...base, top: 0, left: 0, borderTop: bw, borderLeft: bw, borderTopLeftRadius: 6 };
    if (pos === 'tr') return { ...base, top: 0, right: 0, borderTop: bw, borderRight: bw, borderTopRightRadius: 6 };
    if (pos === 'bl') return { ...base, bottom: 0, left: 0, borderBottom: bw, borderLeft: bw, borderBottomLeftRadius: 6 };
    return { ...base, bottom: 0, right: 0, borderBottom: bw, borderRight: bw, borderBottomRightRadius: 6 };
  };

  return (
    <Box
      sx={{
        position: 'absolute',
        top: 0,
        left: 0,
        width: '100%',
        height: '100%',
        pointerEvents: 'none',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        zIndex: 25,
        overflow: 'hidden',
      }}
    >
      {/* Top blur section */}
      <Box
        sx={{
          position: 'absolute',
          top: 0,
          left: 0,
          right: 0,
          height: '17.80%',
          backdropFilter: 'blur(10px)',
          backgroundColor: 'rgba(0, 0, 0, 0.65)',
          zIndex: 24,
        }}
      />

      {/* Bottom blur section */}
      <Box
        sx={{
          position: 'absolute',
          bottom: 0,
          left: 0,
          right: 0,
          height: '26.25%',
          backdropFilter: 'blur(10px)',
          backgroundColor: 'rgba(0, 0, 0, 0.65)',
          zIndex: 24,
        }}
      />

      {/* Left blur section */}
      <Box
        sx={{
          position: 'absolute',
          top: '17.80%',
          bottom: '31.25%',
          left: 0,
          height: '56%',
          width: '27%',
          backdropFilter: 'blur(10px)',
          backgroundColor: 'rgba(0, 0, 0, 0.65)',
          zIndex: 24,
        }}
      />

      {/* Right blur section */}
      <Box
        sx={{
          position: 'absolute',
          top: '17.80%',
          bottom: '31.25%',
          right: 0,
          width: '27.50%',
          height: '56%',
          backdropFilter: 'blur(10px)',
          backgroundColor: 'rgba(0, 0, 0, 0.65)',
          zIndex: 24,
        }}
      />

      {/* Guide Box */}
      <Box
        sx={{
          width: '50%',
          aspectRatio: '1.6 / 1',
          maxWidth: 500,
          border: '3px solid rgba(255,255,255,0.85)',
          borderRadius: '8px',
          boxShadow: '0 0 20px rgba(255,255,255,0.4)',
          position: 'relative',
          zIndex: 26,
          backgroundColor: 'transparent',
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
          zIndex: 26,
        }}
      >
        Place PAN Card Here
      </Typography>
    </Box>
  );
};

export default PanOverlay;