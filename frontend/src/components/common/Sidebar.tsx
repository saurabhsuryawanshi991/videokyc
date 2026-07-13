import React from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import Logo from "./logo-black.svg";
import {
  Box,
  List,
  ListItem,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Typography,
  Divider,
} from '@mui/material';
import DashboardIcon from '@mui/icons-material/Dashboard';
import VideoCallIcon from '@mui/icons-material/VideoCall';
import HistoryIcon from '@mui/icons-material/History';
import SecurityIcon from '@mui/icons-material/Security';
import AssessmentIcon from '@mui/icons-material/Assessment';
import SettingsIcon from '@mui/icons-material/Settings';
import { useAppSelector } from '../../hooks';

interface SidebarProps {
  onClose?: () => void;
}

interface NavItem {
  title: string;
  path: string;
  icon: React.ReactNode;
  roles?: string[];
}

const navItems: NavItem[] = [
  { title: 'Dashboard', path: '/dashboard', icon: <DashboardIcon /> },
  {
    title: 'Sessions',
    path: '/sessions',
    icon: <VideoCallIcon />,
    roles: ['BANK_OFFICER', 'BANK_SUPERVISOR', 'ADMIN'],
  },
  {
    title: 'Recordings',
    path: '/recordings',
    icon: <HistoryIcon />,
    roles: ['BANK_SUPERVISOR', 'ADMIN'],
  },
  {
    title: 'Audit Logs',
    path: '/audit',
    icon: <SecurityIcon />,
    roles: ['ADMIN'],
  },
  {
    title: 'Risk Reports',
    path: '/risk',
    icon: <AssessmentIcon />,
    roles: ['BANK_SUPERVISOR', 'ADMIN'],
  },
  {
    title: 'Settings',
    path: '/settings',
    icon: <SettingsIcon />,
    roles: ['ADMIN'],
  },
];

const Sidebar: React.FC<SidebarProps> = ({ onClose }) => {
  const location = useLocation();
  const navigate = useNavigate();
  const { user } = useAppSelector((state) => state.auth);

  const filteredNavItems = React.useMemo(() => {
    return navItems.filter((item) => {
      if (!item.roles) return true;
      return user && item.roles.includes(user.role);
    });
  }, [user]);

  const handleNavClick = React.useCallback((path: string) => {
    navigate(path);
    if (onClose) {
      onClose();
    }
  }, [navigate, onClose]);

  return (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      {/* Logo Header */}
      
      <Box
        sx={{
          p: 2,
          display: "flex",
          alignItems: "center",
          gap: 1,
        }}
      >
        <Box
          component="img"
          src={`data:image/jpeg;base64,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`} 
          alt="Video KYC"
          sx={{ width: 200, height: 130 }}
        />

        {/* <Box>
          <Typography variant="h6" sx={{ fontWeight: 600, lineHeight: 1.2 }}>
            Video KYC
          </Typography>
          <Typography variant="caption" color="text.secondary">
            Businessnext
          </Typography>
        </Box> */}
      </Box>

      <Divider />

      {/* Navigation */}
      <List sx={{ flexGrow: 1, px: 1 }}>
        {filteredNavItems.map((item) => (
          <ListItem key={item.path} disablePadding sx={{ mb: 0.5 }}>
            <ListItemButton
              selected={location.pathname === item.path}
              onClick={() => handleNavClick(item.path)}
              sx={{
                borderRadius: 1,
                '&.Mui-selected': {
                  backgroundColor: 'primary.light',
                  color: 'primary.contrastText',
                  '& .MuiListItemIcon-root': {
                    color: 'primary.contrastText',
                  },
                },
              }}
            >
              <ListItemIcon sx={{ minWidth: 40 }}>{item.icon}</ListItemIcon>
              <ListItemText primary={item.title} />
            </ListItemButton>
          </ListItem>
        ))}
      </List>

      <Divider />

      {/* User Info */}
      <Box sx={{ p: 2 }}>
        <Typography variant="caption" color="text.secondary" display="block">
          Logged in as
        </Typography>
        <Typography variant="body2" sx={{ fontWeight: 500 }}>
          {user?.first_name} {user?.last_name}
        </Typography>
        <Typography variant="caption" color="text.secondary">
          {user?.role?.replace('_', ' ')}
        </Typography>
      </Box>
    </Box>
  );
};

export default Sidebar;

