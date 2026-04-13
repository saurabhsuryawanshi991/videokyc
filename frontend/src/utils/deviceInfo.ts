export interface DeviceInfo {
  userAgent: string;
  platform: string;
  language: string;
  screenWidth: number;
  screenHeight: number;
  colorDepth: number;
  timezone: string;
  cookiesEnabled: boolean;
  doNotTrack: string | null;
  browserName: string;
  browserVersion: string;
  osName: string;
  isMobile: boolean;
}

export const getDeviceInfo = (): DeviceInfo => {
  const ua = navigator.userAgent;
  
  // Detect browser
  let browserName = 'Unknown';
  let browserVersion = 'Unknown';
  
  if (ua.includes('Firefox/')) {
    browserName = 'Firefox';
    browserVersion = ua.split('Firefox/')[1]?.split(' ')[0] || 'Unknown';
  } else if (ua.includes('Chrome/')) {
    browserName = 'Chrome';
    browserVersion = ua.split('Chrome/')[1]?.split(' ')[0] || 'Unknown';
  } else if (ua.includes('Safari/') && !ua.includes('Chrome')) {
    browserName = 'Safari';
    browserVersion = ua.split('Version/')[1]?.split(' ')[0] || 'Unknown';
  } else if (ua.includes('Edge/') || ua.includes('Edg/')) {
    browserName = 'Edge';
    browserVersion = (ua.split('Edge/')[1] || ua.split('Edg/')[1])?.split(' ')[0] || 'Unknown';
  }
  
  // Detect OS
  let osName = 'Unknown';
  if (ua.includes('Windows')) {
    osName = 'Windows';
  } else if (ua.includes('Mac OS')) {
    osName = 'macOS';
  } else if (ua.includes('Linux')) {
    osName = 'Linux';
  } else if (ua.includes('Android')) {
    osName = 'Android';
  } else if (ua.includes('iOS') || ua.includes('iPhone') || ua.includes('iPad')) {
    osName = 'iOS';
  }
  
  // Check if mobile
  const isMobile = /Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(ua);

  return {
    userAgent: ua,
    platform: navigator.platform,
    language: navigator.language,
    screenWidth: window.screen.width,
    screenHeight: window.screen.height,
    colorDepth: window.screen.colorDepth,
    timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
    cookiesEnabled: navigator.cookieEnabled,
    doNotTrack: navigator.doNotTrack,
    browserName,
    browserVersion,
    osName,
    isMobile,
  };
};

export const getDeviceFingerprint = (): string => {
  const info = getDeviceInfo();
  const fingerprint = [
    info.userAgent,
    info.platform,
    info.language,
    info.screenWidth,
    info.screenHeight,
    info.colorDepth,
    info.timezone,
  ].join('|');
  
  // Simple hash function
  let hash = 0;
  for (let i = 0; i < fingerprint.length; i++) {
    const char = fingerprint.charCodeAt(i);
    hash = ((hash << 5) - hash) + char;
    hash = hash & hash;
  }
  return Math.abs(hash).toString(16);
};

export const storeDeviceInfo = (): void => {
  const info = getDeviceInfo();
  sessionStorage.setItem('deviceInfo', JSON.stringify(info));
};

