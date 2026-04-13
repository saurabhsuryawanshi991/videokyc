/**
 * Utility function to get the client's IP address using WebRTC ICE candidates
 * This uses STUN servers to gather ICE candidates which contain IP addresses
 */
export const getIPAddress = (): Promise<string | null> => {
  return new Promise((resolve) => {
    console.log('Starting IP detection via WebRTC...');
    
    const pc = new RTCPeerConnection({
      iceServers: [
        { urls: 'stun:stun.l.google.com:19302' },
        { urls: 'stun:stun1.l.google.com:19302' },
        { urls: 'stun:stun2.l.google.com:19302' }
      ]
    });

    // Create a data channel to trigger ICE candidate gathering
    pc.createDataChannel('');

    let resolved = false;

    pc.onicecandidate = (event) => {
      if (resolved || !event.candidate) return;

      const candidate = event.candidate.candidate;
      console.log('ICE candidate:', candidate);
      
      // Match IPv4 address pattern - more comprehensive regex
      // This matches both local and public IPs
      const ipMatch = candidate.match(/(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})/);

      if (ipMatch) {
        const ip = ipMatch[1];
        console.log('IP found:', ip);
        // Filter out local/private IPs if needed, but include for now
        if (!ip.startsWith('127.') && !ip.startsWith('0.')) {
          resolved = true;
          resolve(ip);
          pc.close();
          return;
        }
      }
    };

    pc.onicegatheringstatechange = () => {
      console.log('ICE gathering state:', pc.iceGatheringState);
      if (resolved) return;
      
      if (pc.iceGatheringState === 'complete') {
        console.log('ICE gathering complete, no IP found');
        resolve(null);
        pc.close();
      }
    };

    // Note: RTCPeerConnection doesn't have onerror, errors are handled via onicecandidate errors

    // Create offer to trigger ICE candidate gathering
    pc.createOffer()
      .then(offer => {
        console.log('Created offer, setting local description...');
        return pc.setLocalDescription(offer);
      })
      .catch((err) => {
        console.error('Error creating offer:', err);
        resolve(null);
        pc.close();
      });

    // Timeout after 5 seconds
    setTimeout(() => {
      if (!resolved) {
        resolved = true;
        resolve(null);
        pc.close();
      }
    }, 5000);
  });
};

/**
 * Get multiple IP addresses (local and public)
 * Returns an object with localIp and publicIp (if available)
 */
export const getIPAddresses = async (): Promise<{ localIp: string | null; publicIp: string | null }> => {
  const publicIp = await getIPAddress();
  
  // Try to get local IP from RTCPeerConnection internal data
  // Note: Local IP is often not exposed in modern browsers due to privacy
  const localIp = null; // Browser privacy prevents this in most cases
  
  return {
    localIp,
    publicIp
  };
};
