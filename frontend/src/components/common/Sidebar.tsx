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
          src={Logo}
          alt="Video KYC"
          sx={{ width: 200, height: 100 }}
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

