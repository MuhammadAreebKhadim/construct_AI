import { useEffect, useRef, useState } from 'react';
import { MediaFile, Detection } from '@/types/media';
import { mediaService } from '@/services/media.service';

interface ImageViewerProps {
  mediaFile: MediaFile;
  detections?: Detection[];
}

export function ImageViewer({ mediaFile, detections }: ImageViewerProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const imageRef = useRef<HTMLImageElement>(null);
  const [imageLoaded, setImageLoaded] = useState(false);
  const [imageDimensions, setImageDimensions] = useState({ width: 0, height: 0 });

  const imageUrl = mediaService.getMediaUrl(mediaFile, 'original');

  useEffect(() => {
    const img = imageRef.current;
    if (!img) return;

    const handleLoad = () => {
      setImageLoaded(true);
      setImageDimensions({
        width: img.naturalWidth,
        height: img.naturalHeight,
      });
    };

    if (img.complete) {
      handleLoad();
    } else {
      img.addEventListener('load', handleLoad);
      return () => img.removeEventListener('load', handleLoad);
    }
  }, [imageUrl]);

  useEffect(() => {
    if (!detections || !imageLoaded || !canvasRef.current || !imageRef.current) {
      return;
    }

    const canvas = canvasRef.current;
    const ctx = canvas.getContext('2d');
    const img = imageRef.current;

    if (!ctx) return;

    // Set canvas size to match displayed image
    const rect = img.getBoundingClientRect();
    canvas.width = rect.width;
    canvas.height = rect.height;

    // Clear canvas
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // Calculate scale factors
    const scaleX = rect.width / imageDimensions.width;
    const scaleY = rect.height / imageDimensions.height;

    // Draw bounding boxes
    detections.forEach((detection) => {
      const x1 = detection.bbox_x1 * scaleX;
      const y1 = detection.bbox_y1 * scaleY;
      const x2 = detection.bbox_x2 * scaleX;
      const y2 = detection.bbox_y2 * scaleY;
      const width = x2 - x1;
      const height = y2 - y1;

      // Color based on class
      const color = getClassColor(detection.class_name);

      // Draw bounding box
      ctx.strokeStyle = color;
      ctx.lineWidth = 2;
      ctx.strokeRect(x1, y1, width, height);

      // Draw label background
      const label = `${detection.class_name} ${(detection.confidence * 100).toFixed(0)}%`;
      ctx.font = '12px sans-serif';
      const textMetrics = ctx.measureText(label);
      const textHeight = 16;
      const padding = 4;

      ctx.fillStyle = color;
      ctx.fillRect(
        x1,
        y1 - textHeight - padding,
        textMetrics.width + padding * 2,
        textHeight + padding
      );

      // Draw label text
      ctx.fillStyle = 'white';
      ctx.fillText(label, x1 + padding, y1 - padding);
    });
  }, [detections, imageLoaded, imageDimensions]);

  const getClassColor = (className: string): string => {
    // Color mapping for different classes
    const colorMap: Record<string, string> = {
      person: '#3b82f6', // blue
      hardhat: '#22c55e', // green
      'no-hardhat': '#ef4444', // red
      'safety vest': '#22c55e', // green
      'no-safety vest': '#ef4444', // red
      'safety-vest': '#22c55e', // green
      'no-safety-vest': '#ef4444', // red
      gloves: '#22c55e', // green
      'no-gloves': '#ef4444', // red
      mask: '#22c55e', // green
      'no-mask': '#ef4444', // red
      goggles: '#22c55e', // green
      'no-goggles': '#ef4444', // red
      'safety shoes': '#22c55e', // green
      excavator: '#f59e0b', // amber
      'wheel loader': '#f59e0b', // amber
      'dump truck': '#f59e0b', // amber
    };

    return colorMap[className.toLowerCase()] || '#6b7280'; // gray as fallback
  };

  return (
    <div className="relative rounded-lg overflow-hidden bg-gray-100">
      <img
        ref={imageRef}
        src={imageUrl}
        alt={mediaFile.file_name}
        className="w-full h-auto"
        crossOrigin="anonymous"
      />
      {detections && detections.length > 0 && (
        <canvas
          ref={canvasRef}
          className="absolute top-0 left-0 w-full h-full pointer-events-none"
        />
      )}
    </div>
  );
}
