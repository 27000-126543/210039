export type TaskStatus = 
  | 'pending'
  | 'active_site_detection'
  | 'param_validation'
  | 'calculating'
  | 'reaction_scan'
  | 'completed'
  | 'error';

export type UserRole = 'researcher' | 'chemist' | 'biologist' | 'admin' | 'user';

export type QMMethod = 'HF' | 'B3LYP' | 'PBE' | 'M06-2X' | 'wB97XD';
export type BasisSet = 'STO-3G' | '3-21G' | '6-31G' | '6-31G(d)' | 'def2-SVP' | 'def2-TZVP';

export interface User {
  id: string;
  username: string;
  email: string;
  role: UserRole;
  full_name?: string;
  group_id?: string;
  is_active: boolean;
  created_at: string;
}

export interface Task {
  id: string;
  name: string;
  description?: string;
  status: TaskStatus;
  enzyme_name?: string;
  enzyme_ec?: string;
  reaction_type?: string;
  qm_method: QMMethod;
  basis_set: BasisSet;
  qm_region_size: number;
  progress: number;
  reaction_barrier?: number;
  qm_region_residues: string[];
  active_site_residues: string[];
  pdb_file_id?: string;
  user_id: string;
  group_id?: string;
  created_at: string;
  updated_at: string;
  started_at?: string;
  completed_at?: string;
  error_message?: string;
  username?: string;
  group_name?: string;
}

export interface TaskDetail extends Task {
  username?: string;
  group_name?: string;
  computation_logs?: ComputationLog[];
  adjustment_logs?: AdjustmentLog[];
  energy_profile?: EnergyProfilePoint[];
  mutation_recommendations?: MutationRecommendation[];
}

export interface ComputationLog {
  id: string;
  task_id: string;
  log_type: string;
  message: string;
  metrics?: Record<string, number>;
  created_at: string;
}

export interface AdjustmentLog {
  id: string;
  task_id: string;
  adjustment_type: string;
  old_value: string;
  new_value: string;
  reason: string;
  metrics?: Record<string, number>;
  created_at: string;
}

export interface EnergyProfilePoint {
  id: string;
  task_id: string;
  step: number;
  reaction_coordinate: number;
  energy: number;
  gradient_norm: number;
  boundary_error: number;
  scf_converged: boolean;
  created_at: string;
}

export interface MutationRecommendation {
  id: string;
  task_id: string;
  residue_id: string;
  original_residue: string;
  mutated_residue: string;
  chain: string;
  sequence: number;
  predicted_barrier_reduction: number;
  confidence_score: number;
  reasoning: string;
  created_at: string;
}

export interface APIResponse<T = any> {
  success: boolean;
  message: string;
  data: T;
  error_code?: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface DashboardStats {
  total_tasks: number;
  completed_tasks: number;
  running_tasks: number;
  error_tasks: number;
  avg_reaction_barrier: number;
  avg_computation_time: number;
  completion_rate: number;
}

export interface ApprovalRecord {
  id: string;
  task_id: string;
  user_id: string;
  approval_level: number;
  status: 'pending' | 'approved' | 'rejected';
  comments?: string;
  checks?: Record<string, boolean>;
  created_at: string;
}
