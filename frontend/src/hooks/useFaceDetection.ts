import { useEffect, useRef, useState } from 'react'
import * as faceapi from 'face-api.js'

export interface FaceDetectionResult {
  isAligned: boolean
  isBlinking: boolean
  isLookingLeft: boolean
  isLookingRight: boolean
  isLookingUp: boolean
  isLookingDown: boolean
  isSmiling: boolean
  score: number
  isTooDark: boolean
  isTooBright: boolean
  isBlurry: boolean
  brightness: number
  blurScore: number
}

export const useFaceDetection = (
  videoRef: React.RefObject<HTMLVideoElement>,
  isActive: boolean
) => {
  const [modelsLoaded, setModelsLoaded] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [result, setResult] = useState<FaceDetectionResult>({
    isAligned: false,
    isBlinking: false,
    isLookingLeft: false,
    isLookingRight: false,
    isLookingUp: false,
    isLookingDown: false,
    isSmiling: false,
    score: 0,
    isTooDark: false,
    isTooBright: false,
    isBlurry: false,
    brightness: 0,
    blurScore: 0,
  })

  const canvasRef = useRef<HTMLCanvasElement>(null)
  const intervalRef = useRef<NodeJS.Timeout | null>(null)
  const alignedFrames = useRef(0)
  const blinkFrames = useRef(0)

  // --- Load Models ---
  useEffect(() => {
    const load = async () => {
      try {
        const MODEL_URL =
          'https://raw.githubusercontent.com/justadudewhohacks/face-api.js/master/weights'
        await Promise.all([
          faceapi.nets.tinyFaceDetector.loadFromUri(MODEL_URL),
          faceapi.nets.faceLandmark68Net.loadFromUri(MODEL_URL),
          faceapi.nets.faceExpressionNet.loadFromUri(MODEL_URL),
        ])
        setModelsLoaded(true)
      } catch {
        setError('Model loading failed')
      }
    }
    load()
  }, [])

  // --- Helper functions ---
  const getCenter = (pts: faceapi.Point[]) => {
    const sum = pts.reduce(
      (acc, point) => ({ x: acc.x + point.x, y: acc.y + point.y }),
      { x: 0, y: 0 }
    )
    return { x: sum.x / pts.length, y: sum.y / pts.length }
  }

  const getEAR = (eye: faceapi.Point[]): number => {
    const v1 = Math.hypot(eye[1].x - eye[5].x, eye[1].y - eye[5].y)
    const v2 = Math.hypot(eye[2].x - eye[4].x, eye[2].y - eye[4].y)
    const h = Math.hypot(eye[0].x - eye[3].x, eye[0].y - eye[3].y)
    return (v1 + v2) / (2 * h)
  }

  // --- Image Quality Functions ---
  const calculateBrightness = (imageData: ImageData): number => {
    const data = imageData.data
    let totalLuma = 0
    // Skip every 4th pixel for performance
    for (let i = 0; i < data.length; i += 16) {
      const r = data[i]
      const g = data[i + 1]
      const b = data[i + 2]
      // Standard perceived luminance coefficients
      totalLuma += 0.299 * r + 0.587 * g + 0.114 * b
    }
    const pixelsSampled = data.length / 16
    return totalLuma / pixelsSampled
  }

  const calculateBlur = (imageData: ImageData): number => {
    const { width, height, data } = imageData
    // We only need grayscale data for edge detection
    const grayscale = new Float32Array(width * height)
    for (let i = 0; i < data.length; i += 4) {
      grayscale[i / 4] = 0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2]
    }

    // Standard 3x3 Laplacian edge-detection kernel
    const laplacianKernel = [
      0, 1, 0,
      1, -4, 1,
      0, 1, 0
    ]

    let mean = 0
    let variance = 0
    let edgePixelCount = 0
    const edgeData = new Float32Array(width * height)

    // Convolve with Laplacian kernel (ignoring borders for simplicity)
    for (let y = 1; y < height - 1; y++) {
      for (let x = 1; x < width - 1; x++) {
        const center = y * width + x
        let sum = 0

        sum += grayscale[center - width] * laplacianKernel[1] // Top
        sum += grayscale[center - 1] * laplacianKernel[3] // Left
        sum += grayscale[center] * laplacianKernel[4] // Center
        sum += grayscale[center + 1] * laplacianKernel[5] // Right
        sum += grayscale[center + width] * laplacianKernel[7] // Bottom

        edgeData[center] = sum
        mean += sum
        edgePixelCount++
      }
    }

    mean /= edgePixelCount

    // Compute variance
    for (let y = 1; y < height - 1; y++) {
      for (let x = 1; x < width - 1; x++) {
        const center = y * width + x
        const diff = edgeData[center] - mean
        variance += diff * diff
      }
    }

    return variance / edgePixelCount
  }

  // --- Main detection loop ---
  useEffect(() => {
    if (!modelsLoaded || !isActive || !videoRef.current) return

    const video = videoRef.current
    const canvas = canvasRef.current

    // Function to resize canvas to match video display size
    const resizeCanvas = () => {
      if (canvas && video) {
        const displayWidth = video.clientWidth || video.offsetWidth || 640
        const displayHeight = video.clientHeight || video.offsetHeight || 480
        
        // Only resize if dimensions have changed significantly
        if (Math.abs(canvas.width - displayWidth) > 5 || Math.abs(canvas.height - displayHeight) > 5) {
          canvas.width = displayWidth
          canvas.height = displayHeight
        }
      }
    }

    // Initial resize
    resizeCanvas()

    // Also listen for resize events
    const handleResize = () => resizeCanvas()
    window.addEventListener('resize', handleResize)

    const detect = async () => {
      if (!video || video.readyState !== 4) return

      // Resize canvas before each detection to handle dynamic sizing
      resizeCanvas()

      const detection = await faceapi
        .detectSingleFace(
          video,
          new faceapi.TinyFaceDetectorOptions({ inputSize: 416, scoreThreshold: 0.5 })
        )
        .withFaceLandmarks()
        .withFaceExpressions()

      if (!detection) {
        alignedFrames.current = 0
        blinkFrames.current = 0
        // Reset quality metrics when no face detected (camera covered or no face in frame)
        setResult((prev) => ({ ...prev, isAligned: false, brightness: 0, blurScore: 0 }))
        if (canvas) canvas.getContext('2d')?.clearRect(0, 0, canvas.width, canvas.height)
        return
      }

      const { box, score } = detection.detection
      const landmarks = detection.landmarks
      const expressions = detection.expressions

      const vw = video.videoWidth
      const vh = video.videoHeight
      const displayW = video.clientWidth
      const displayH = video.clientHeight
      const scaleX = displayW / vw
      const scaleY = displayH / vh

      // --- Alignment checks ---
      // Relaxed alignment but stricter on left/right
      const targetX = displayW / 2
      const targetY = displayH * 0.5
      // More lenient vertically but stricter horizontally
      const radiusX = displayW * 0.30
      const radiusY = displayH * 0.45
      const marginX = radiusX * 0.8  // More lenient margin
      const marginY = radiusY * 0.8  // More lenient margin

      const faceCenterX = (box.x + box.width / 2) * scaleX
      const faceCenterY = (box.y + box.height / 2) * scaleY
      const faceRatio = (box.width * box.height) / (vw * vh)

      const insideEllipse =
        Math.pow(faceCenterX - targetX, 2) / (radiusX * radiusX) +
        Math.pow(faceCenterY - targetY, 2) / (radiusY * radiusY) <=
        1

      const boxInside =
        box.x * scaleX > targetX - marginX &&
        (box.x + box.width) * scaleX < targetX + marginX &&
        box.y * scaleY > targetY - marginY &&
        (box.y + box.height) * scaleY < targetY + marginY

      const leftEye = landmarks.getLeftEye()
      const rightEye = landmarks.getRightEye()
      const l = getCenter(leftEye)
      const r = getCenter(rightEye)

      const roll = (Math.atan2(r.y - l.y, r.x - l.x) * 180) / Math.PI

      const alignedRaw =
        insideEllipse &&
        boxInside &&
        faceRatio > 0.05 &&
        faceRatio < 0.50 &&
        Math.abs(roll) < 20 &&
        score > 0.40

      alignedFrames.current = alignedRaw ? alignedFrames.current + 1 : 0
      const isAligned = alignedFrames.current >= 3 // Require 3 consecutive frames

      // --- Blinking ---
      const ear = (getEAR(leftEye) + getEAR(rightEye)) / 2
      // Very low threshold (0.25) for instant blink detection - EAR typically ranges 0.2-0.3 when eyes are open
      // blink drops to ~0.1-0.2
      const isBlinking = ear < 0.28

      // --- Head orientation ---
      const nose = landmarks.getNose()[6]
      const eyeDist = r.x - l.x
      const yaw = (nose.x - (l.x + eyeDist / 2)) / eyeDist
      const  isLookingRight = yaw < -0.28
      const isLookingLeft = yaw > 0.28

      const mouth = landmarks.getMouth()
      const eyeMidY = (l.y + r.y) / 2
      const pitch = (nose.y - eyeMidY) / (mouth[0].y - nose.y)
      const  isLookingUp = pitch < 0.52
      const isLookingDown = pitch > 1.78

      const isSmiling = expressions.happy > 0.66

      // --- Image Quality Assessment ---
      // We draw a small version of the video to a temporary off-screen canvas to do pixel analysis
      const tempCanvas = document.createElement('canvas')
      const tempCtx = tempCanvas.getContext('2d')
      const sampleSize = 150 // 150x150 is plenty big enough for brightness/blur and fast to process
      tempCanvas.width = sampleSize
      tempCanvas.height = sampleSize

      let isTooDark = false
      let isTooBright = false
      let isBlurry = false
      let brightness = 0
      let blurScore = 0

      if (tempCtx) {
        tempCtx.drawImage(video, 0, 0, sampleSize, sampleSize)
        const imageData = tempCtx.getImageData(0, 0, sampleSize, sampleSize)

        // Check brightness
        brightness = calculateBrightness(imageData)
        // Very low threshold to detect covered/blocked camera
        // Also detect very bright (direct sunlight into lens)
        isTooDark = brightness < 20
        isTooBright = brightness > 230

        // Check blur (Variance of Laplacian)
        blurScore = calculateBlur(imageData)
        // High variance = sharp edges (in focus)
        // Low variance = no sharp edges (blurry) - also covered camera will have very low variance
        isBlurry = blurScore < 30

        // NOTE: Optional debug logging:
        // console.log(`Brightness: ${Math.round(brightness)} (Dark: ${isTooDark}, Bright: ${isTooBright}) | Blur score: ${Math.round(blurScore)} (Blurry: ${isBlurry})`)
      }


      // --- Set result state ---
      setResult({
        isAligned,
        isBlinking,
        isLookingLeft,
        isLookingRight,
        isLookingUp,
        isLookingDown,
        isSmiling,
        score,
        isTooDark,
        isTooBright,
        isBlurry,
        brightness,
        blurScore,
      })

      // --- Draw landmarks ---
      if (canvas) {
        const ctx = canvas.getContext('2d')
        if (!ctx) return
        ctx.clearRect(0, 0, canvas.width, canvas.height)

        // Small dots only - no lines
        const dotSize = Math.max(1, Math.min(canvas.width, canvas.height) / 400)
        
        ctx.fillStyle = 'rgba(0, 255, 0, 0.8)'
        
        // Draw all 68 landmarks as small dots
        for (let i = 0; i < landmarks.positions.length; i++) {
          const pt = landmarks.positions[i]
          if (pt) {
            ctx.beginPath()
            ctx.arc(pt.x * scaleX, pt.y * scaleY, dotSize, 0, Math.PI * 2)
            ctx.fill()
          }
        }
      }
    }

    intervalRef.current = setInterval(detect, 150)

    return () => {
      if (intervalRef.current) clearInterval(intervalRef.current)
      window.removeEventListener('resize', handleResize)
    }
  }, [modelsLoaded, isActive, videoRef])

  return { ...result, modelsLoaded, error, canvasRef }
}