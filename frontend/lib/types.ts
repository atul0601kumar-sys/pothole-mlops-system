export type Role = "admin" | "inspector" | "viewer" | "client";

export type AuthUser = {
  id: number;
  username: string;
  email: string;
  full_name?: string | null;
  role: Role;
  is_active?: boolean;
};

export type MetricSummary = {
  total_predictions: number;
  images_processed: number;
  videos_processed: number;
  potholes_detected: number;
  average_confidence: number;
  average_inference_time: number;
  low_confidence_predictions: number;
  failed_predictions: number;
  model_version: string;
};

export type TrendPoint = {
  date: string;
  total_predictions: number;
  average_confidence: number;
  average_inference_time: number;
};

export type SeverityDistributionPoint = {
  severity: string;
  count: number;
};

export type DetectionOverTimePoint = {
  date: string;
  pothole_count: number;
};

export type RoadwisePotholePoint = {
  road_name: string;
  pothole_count: number;
};

export type RepairStatusPoint = {
  status: string;
  count: number;
};

export type MonitoringAnalytics = {
  total_detections: number;
  high_severity: number;
  medium_severity: number;
  low_severity: number;
  critical_severity: number;
  average_confidence: number;
  videos_processed: number;
  images_processed: number;
  severity_distribution: SeverityDistributionPoint[];
  detections_over_time: DetectionOverTimePoint[];
  roadwise_potholes: RoadwisePotholePoint[];
  repair_status_distribution: RepairStatusPoint[];
};

export type DetectionHistoryItem = {
  id: number;
  file_name: string;
  input_type: string;
  uploaded_file_path?: string;
  total_detections: number;
  average_confidence: number;
  inference_time: number;
  severity_summary: string;
  model_version: string;
  status: string;
  workflow_status?: string | null;
  project_id?: number | null;
  assigned_contractor?: string | null;
  repair_deadline?: string | null;
  before_repair_image_path?: string | null;
  after_repair_image_path?: string | null;
  road_name?: string | null;
  area_name?: string | null;
  city?: string | null;
  state?: string | null;
  country?: string | null;
  pincode?: string | null;
  metadata_json?: Record<string, unknown>;
  created_at: string;
  output_file_path?: string;
};

export type Project = {
  id: number;
  name: string;
  client_name: string;
  road_name?: string | null;
  area?: string | null;
  city?: string | null;
  state?: string | null;
  start_date?: string | null;
  status: string;
  created_at: string;
  detections_count: number;
};

export type GeoFeature = {
  type: "Feature";
  geometry: {
    type: "Point";
    coordinates: [number, number];
  };
  properties: {
    id?: number;
    project_id?: number | null;
    severity?: string;
    confidence?: number;
    road_name?: string | null;
    area_name?: string | null;
    city?: string | null;
    state?: string | null;
    timestamp?: string;
    repair_status?: string | null;
    image_url?: string | null;
    file_name?: string;
    is_duplicate_location?: boolean;
    [key: string]: unknown;
  };
};

export type GeoJsonCollection = {
  type: "FeatureCollection";
  features: GeoFeature[];
};

export type ReportPreviewSummary = {
  total_records: number;
  total_detections: number;
  average_confidence: number;
  high_severity: number;
  medium_severity: number;
  low_severity: number;
  critical_open: number;
};

export type ReportHistoryItem = {
  id: number;
  file_name: string;
  report_format: string;
  file_path: string;
  severity?: string | null;
  project_id?: number | null;
  date_from?: string | null;
  date_to?: string | null;
  total_records: number;
  generated_by: string;
  created_at: string;
};

export type ReportGenerateResponse = {
  id: number;
  file_name: string;
  report_format: string;
  download_url: string;
  total_records: number;
  created_at: string;
};
