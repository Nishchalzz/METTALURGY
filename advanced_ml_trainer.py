"""
Advanced ML Trainer for Large LCA Dataset
Trains sophisticated ML models on 100k+ LCA records for data filling and predictions
"""

import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor, ExtraTreesRegressor
from sklearn.model_selection import train_test_split, cross_val_score, GridSearchCV
from sklearn.preprocessing import StandardScaler, LabelEncoder, OneHotEncoder
from sklearn.metrics import mean_absolute_error, r2_score, mean_squared_error
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
import xgboost as xgb
import joblib
import logging
from pathlib import Path
import json
from typing import Dict, List, Tuple
import warnings
warnings.filterwarnings('ignore')

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AdvancedLCAMLTrainer:
    def __init__(self, dataset_path: str):
        """Initialize advanced ML trainer"""
        self.dataset_path = Path(dataset_path)
        self.models = {}
        self.pipelines = {}
        self.feature_importance = {}
        self.performance_metrics = {}

        # Target variables for prediction
        self.target_columns = [
            'energy_input_mj_kg',
            'electricity_kwh_kg',
            'co2_emissions_kg_kg',
            'water_usage_l_kg',
            'cost_usd_kg',
            'end_of_life_recycling_rate'
        ]

        # Load and prepare data
        self.df = self.load_and_prepare_data()

    def load_and_prepare_data(self) -> pd.DataFrame:
        """Load and prepare the large dataset"""
        logger.info(f"Loading dataset from {self.dataset_path}")

        df = pd.read_csv(self.dataset_path)
        logger.info(f"Loaded {len(df):,} records with {df.shape[1]} features")

        # Data quality checks
        logger.info("Performing data quality checks...")

        # Remove duplicates
        initial_size = len(df)
        df = df.drop_duplicates()
        logger.info(f"Removed {initial_size - len(df):,} duplicate records")

        # Handle missing values
        numeric_columns = df.select_dtypes(include=[np.number]).columns
        categorical_columns = df.select_dtypes(include=['object']).columns

        # Fill numeric missing values with median
        for col in numeric_columns:
            if df[col].isnull().sum() > 0:
                df[col] = df[col].fillna(df[col].median())

        # Fill categorical missing values
        for col in categorical_columns:
            if df[col].isnull().sum() > 0:
                df[col] = df[col].fillna('unknown')

        # Remove outliers (beyond 3 standard deviations)
        for col in self.target_columns:
            if col in df.columns:
                mean_val = df[col].mean()
                std_val = df[col].std()
                lower_bound = mean_val - 3 * std_val
                upper_bound = mean_val + 3 * std_val
                outlier_mask = (df[col] >= lower_bound) & (df[col] <= upper_bound)
                df = df[outlier_mask]

        logger.info(f"Final dataset size: {len(df):,} records")
        return df

    def prepare_features(self) -> Tuple[pd.DataFrame, Dict]:
        """Prepare features for ML training"""
        logger.info("Preparing features for ML training...")

        df_features = self.df.copy()

        # Feature engineering
        # 1. Circularity metrics
        df_features['circularity_score'] = df_features['recycled_content_percent'] / 100
        df_features['virgin_material_ratio'] = df_features['primary_material_kg']

        # 2. Energy efficiency metrics
        if 'electricity_kwh_kg' in df_features.columns and 'energy_input_mj_kg' in df_features.columns:
            df_features['electricity_ratio'] = df_features['electricity_kwh_kg'] / (df_features['energy_input_mj_kg'] + 1e-6)

        # 3. Environmental efficiency
        if 'co2_emissions_kg_kg' in df_features.columns and 'energy_input_mj_kg' in df_features.columns:
            df_features['co2_per_energy'] = df_features['co2_emissions_kg_kg'] / (df_features['energy_input_mj_kg'] + 1e-6)

        # 4. Water efficiency
        if 'water_usage_l_kg' in df_features.columns and 'energy_input_mj_kg' in df_features.columns:
            df_features['water_per_energy'] = df_features['water_usage_l_kg'] / (df_features['energy_input_mj_kg'] + 1e-6)

        # 5. Economic efficiency
        if 'cost_usd_kg' in df_features.columns and 'energy_input_mj_kg' in df_features.columns:
            df_features['cost_per_energy'] = df_features['cost_usd_kg'] / (df_features['energy_input_mj_kg'] + 1e-6)

        # 6. Technology advancement score
        tech_scores = {'conventional': 1, 'improved': 2, 'best_available': 3, 'emerging': 4}
        if 'technology_level' in df_features.columns:
            df_features['tech_score'] = df_features['technology_level'].map(tech_scores).fillna(1)

        # 7. Facility scale factor
        size_scores = {'small': 1, 'medium': 2, 'large': 3, 'very_large': 4}
        if 'facility_size' in df_features.columns:
            df_features['facility_scale'] = df_features['facility_size'].map(size_scores).fillna(2)

        # 8. Energy source sustainability
        energy_sustainability = {'renewable': 4, 'mixed': 3, 'grid_mix': 2, 'fossil': 1}
        if 'energy_source' in df_features.columns:
            df_features['energy_sustainability'] = df_features['energy_source'].map(energy_sustainability).fillna(2)

        # 9. Temporal features
        if 'year' in df_features.columns:
            df_features['years_since_2015'] = df_features['year'] - 2015
            df_features['tech_maturity'] = np.minimum(df_features['years_since_2015'] * 0.1, 1.0)

        # 10. Metal-specific features
        metal_complexity = {
            'aluminum': 3, 'copper': 2, 'steel': 2, 'iron': 1,
            'titanium': 5, 'magnesium': 4, 'rare_earth': 6,
            'platinum': 6, 'gold': 4, 'silver': 3
        }
        if 'metal_type' in df_features.columns:
            df_features['metal_complexity'] = df_features['metal_type'].map(metal_complexity).fillna(2)

        # Define feature categories
        feature_info = {
            'categorical_features': [
                'metal_type', 'process_type', 'location', 'category',
                'source', 'facility_size', 'technology_level',
                'energy_source', 'product_quality', 'certification'
            ],
            'numerical_features': [
                'recycled_content_percent', 'primary_material_kg', 'transport_tkm',
                'year', 'efficiency', 'circularity_score', 'virgin_material_ratio',
                'electricity_ratio', 'co2_per_energy', 'water_per_energy',
                'cost_per_energy', 'tech_score', 'facility_scale',
                'energy_sustainability', 'years_since_2015', 'tech_maturity',
                'metal_complexity'
            ]
        }

        # Filter features that actually exist in the dataset
        feature_info['categorical_features'] = [
            f for f in feature_info['categorical_features'] if f in df_features.columns
        ]
        feature_info['numerical_features'] = [
            f for f in feature_info['numerical_features'] if f in df_features.columns
        ]

        logger.info(f"Categorical features: {len(feature_info['categorical_features'])}")
        logger.info(f"Numerical features: {len(feature_info['numerical_features'])}")

        return df_features, feature_info

    def create_preprocessing_pipeline(self, feature_info: Dict) -> ColumnTransformer:
        """Create preprocessing pipeline"""
        categorical_transformer = OneHotEncoder(handle_unknown='ignore', sparse_output=False)
        numerical_transformer = StandardScaler()

        preprocessor = ColumnTransformer(
            transformers=[
                ('num', numerical_transformer, feature_info['numerical_features']),
                ('cat', categorical_transformer, feature_info['categorical_features'])
            ]
        )

        return preprocessor

    def train_advanced_models(self, X: pd.DataFrame, y: pd.Series, target_name: str) -> Dict:
        """Train multiple advanced models for a target variable"""
        logger.info(f"Training models for {target_name}...")

        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=None
        )

        # Define models
        models = {
            'random_forest': RandomForestRegressor(
                n_estimators=200,
                max_depth=20,
                min_samples_split=5,
                min_samples_leaf=2,
                random_state=42,
                n_jobs=-1
            ),
            'gradient_boosting': GradientBoostingRegressor(
                n_estimators=200,
                max_depth=8,
                learning_rate=0.1,
                random_state=42
            ),
            'extra_trees': ExtraTreesRegressor(
                n_estimators=200,
                max_depth=20,
                min_samples_split=5,
                random_state=42,
                n_jobs=-1
            ),
            'xgboost': xgb.XGBRegressor(
                n_estimators=200,
                max_depth=8,
                learning_rate=0.1,
                random_state=42,
                n_jobs=-1
            )
        }

        model_results = {}

        for model_name, model in models.items():
            logger.info(f"Training {model_name}...")

            # Train model
            model.fit(X_train, y_train)

            # Predictions
            y_pred_train = model.predict(X_train)
            y_pred_test = model.predict(X_test)

            # Metrics
            train_r2 = r2_score(y_train, y_pred_train)
            test_r2 = r2_score(y_test, y_pred_test)
            test_mae = mean_absolute_error(y_test, y_pred_test)
            test_rmse = np.sqrt(mean_squared_error(y_test, y_pred_test))

            # Cross-validation
            cv_scores = cross_val_score(model, X_train, y_train, cv=5, scoring='r2')

            model_results[model_name] = {
                'model': model,
                'train_r2': train_r2,
                'test_r2': test_r2,
                'test_mae': test_mae,
                'test_rmse': test_rmse,
                'cv_mean': cv_scores.mean(),
                'cv_std': cv_scores.std()
            }

            logger.info(f"{model_name} - R²: {test_r2:.4f}, MAE: {test_mae:.4f}, CV: {cv_scores.mean():.4f}±{cv_scores.std():.4f}")

        # Select best model based on test R²
        best_model_name = max(model_results.keys(), key=lambda k: model_results[k]['test_r2'])
        logger.info(f"Best model for {target_name}: {best_model_name}")

        return model_results, best_model_name

    def train_all_targets(self):
        """Train models for all target variables"""
        logger.info("Starting training for all target variables...")

        # Prepare features
        df_features, feature_info = self.prepare_features()

        # Create feature matrix
        all_features = feature_info['numerical_features'] + feature_info['categorical_features']
        X = df_features[all_features].copy()

        # Create preprocessing pipeline
        preprocessor = self.create_preprocessing_pipeline(feature_info)

        for target in self.target_columns:
            if target not in self.df.columns:
                logger.warning(f"Target {target} not found in dataset, skipping...")
                continue

            logger.info(f"\n{'='*60}")
            logger.info(f"TRAINING MODELS FOR: {target.upper()}")
            logger.info(f"{'='*60}")

            # Get target values
            y = self.df[target].copy()

            # Remove rows where target is missing
            valid_mask = y.notna()
            X_valid = X[valid_mask]
            y_valid = y[valid_mask]

            if len(y_valid) < 1000:
                logger.warning(f"Not enough data for {target} ({len(y_valid)} records), skipping...")
                continue

            # Fit preprocessor and transform features
            X_processed = preprocessor.fit_transform(X_valid)

            # Convert to DataFrame for easier handling
            feature_names = (feature_info['numerical_features'] +
                           list(preprocessor.named_transformers_['cat'].get_feature_names_out(feature_info['categorical_features'])))

            X_processed_df = pd.DataFrame(X_processed, columns=feature_names)

            # Train models
            model_results, best_model_name = self.train_advanced_models(X_processed_df, y_valid, target)

            # Create pipeline with best model
            best_pipeline = Pipeline([
                ('preprocessor', preprocessor),
                ('model', model_results[best_model_name]['model'])
            ])

            # Store results
            self.pipelines[target] = best_pipeline
            self.models[target] = model_results
            self.performance_metrics[target] = model_results[best_model_name]

            # Feature importance (for tree-based models)
            if hasattr(model_results[best_model_name]['model'], 'feature_importances_'):
                importance_scores = model_results[best_model_name]['model'].feature_importances_
                self.feature_importance[target] = dict(zip(feature_names, importance_scores))

        logger.info("\n" + "="*60)
        logger.info("TRAINING COMPLETED FOR ALL TARGETS")
        logger.info("="*60)

    def save_models(self, output_dir: str = "trained_models"):
        """Save all trained models and metadata"""
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)

        # Save pipelines
        for target, pipeline in self.pipelines.items():
            model_file = output_path / f"{target}_pipeline.joblib"
            joblib.dump(pipeline, model_file)
            logger.info(f"Saved {target} pipeline to {model_file}")

        # Save metadata
        metadata = {
            'target_columns': self.target_columns,
            'performance_metrics': {
                target: {k: v for k, v in metrics.items() if k != 'model'}
                for target, metrics in self.performance_metrics.items()
            },
            'feature_importance': self.feature_importance,
            'dataset_info': {
                'total_records': len(self.df),
                'features': self.df.shape[1],
                'metal_types': list(self.df['metal_type'].unique()) if 'metal_type' in self.df.columns else [],
                'date_range': f"{self.df['year'].min()}-{self.df['year'].max()}" if 'year' in self.df.columns else "unknown"
            }
        }

        metadata_file = output_path / "model_metadata.json"
        with open(metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2, default=str)

        logger.info(f"Saved metadata to {metadata_file}")

    def generate_performance_report(self):
        """Generate comprehensive performance report"""
        logger.info("\n" + "="*80)
        logger.info("COMPREHENSIVE MODEL PERFORMANCE REPORT")
        logger.info("="*80)

        for target, metrics in self.performance_metrics.items():
            logger.info(f"\n{target.upper()}")
            logger.info("-" * len(target))
            logger.info(f"Test R²: {metrics['test_r2']:.4f}")
            logger.info(f"Test MAE: {metrics['test_mae']:.4f}")
            logger.info(f"Test RMSE: {metrics['test_rmse']:.4f}")
            logger.info(f"CV Score: {metrics['cv_mean']:.4f} ± {metrics['cv_std']:.4f}")

            # Top 5 important features
            if target in self.feature_importance:
                importance = self.feature_importance[target]
                top_features = sorted(importance.items(), key=lambda x: x[1], reverse=True)[:5]
                logger.info(f"Top 5 Features:")
                for i, (feature, score) in enumerate(top_features, 1):
                    logger.info(f"  {i}. {feature}: {score:.4f}")

if __name__ == "__main__":
    # Check if large dataset exists
    dataset_path = "datasets/large_lca_dataset_100k.csv"

    if not Path(dataset_path).exists():
        logger.error(f"Large dataset not found at {dataset_path}")
        logger.info("Please run scale_up_dataset.py first")
        exit(1)

    # Initialize and train
    trainer = AdvancedLCAMLTrainer(dataset_path)

    # Train all models
    trainer.train_all_targets()

    # Save models
    trainer.save_models()

    # Generate report
    trainer.generate_performance_report()

    logger.info("\n" + "="*80)
    logger.info("ADVANCED ML TRAINING COMPLETED SUCCESSFULLY!")
    logger.info("="*80)