"""
ML Data Filler for AI-Driven LCA Tool
Predicts missing LCA parameters using machine learning models
"""

import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import mean_absolute_error, r2_score
import joblib
import logging
from typing import Dict, List, Tuple, Optional

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class LCADataFiller:
    def __init__(self):
        """Initialize ML-based LCA data filler"""
        self.models = {}
        self.scalers = {}
        self.encoders = {}
        self.feature_columns = []
        self.target_columns = [
            'energy_input_mj_kg',
            'electricity_kwh_kg',
            'co2_emissions_kg_kg',
            'water_usage_l_kg',
            'transport_tkm'
        ]

    def prepare_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Prepare features for ML training"""
        df_processed = df.copy()

        # Encode categorical variables
        categorical_cols = ['metal_type', 'process_type', 'location', 'category', 'source_database']

        for col in categorical_cols:
            if col in df_processed.columns:
                if col not in self.encoders:
                    self.encoders[col] = LabelEncoder()
                    df_processed[f'{col}_encoded'] = self.encoders[col].fit_transform(df_processed[col].astype(str))
                else:
                    # Handle unseen categories during prediction
                    try:
                        df_processed[f'{col}_encoded'] = self.encoders[col].transform(df_processed[col].astype(str))
                    except ValueError:
                        # For unseen categories, use most frequent category
                        df_processed[f'{col}_encoded'] = 0

        # Create interaction features
        if 'recycled_content_percent' in df_processed.columns and 'primary_material_kg' in df_processed.columns:
            df_processed['recycling_efficiency'] = df_processed['recycled_content_percent'] / 100 * df_processed['primary_material_kg']

        # Create circularity score
        if 'recycled_content_percent' in df_processed.columns:
            df_processed['circularity_score'] = df_processed['recycled_content_percent'] / 100

        return df_processed

    def train_models(self, df: pd.DataFrame) -> Dict[str, float]:
        """Train ML models for each target variable"""
        logger.info("Training ML models for data filling...")

        # Prepare features
        df_processed = self.prepare_features(df)

        # Define feature columns (excluding target columns and original categorical columns)
        exclude_cols = self.target_columns + ['process_id', 'name', 'metal_type', 'process_type', 'location', 'category', 'source_database', 'source_file']
        self.feature_columns = [col for col in df_processed.columns if col not in exclude_cols]

        logger.info(f"Using features: {self.feature_columns}")

        results = {}

        for target in self.target_columns:
            if target not in df_processed.columns:
                continue

            logger.info(f"Training model for {target}")

            # Prepare data
            X = df_processed[self.feature_columns].fillna(0)
            y = df_processed[target].fillna(df_processed[target].median())

            # Split data
            X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

            # Scale features
            self.scalers[target] = StandardScaler()
            X_train_scaled = self.scalers[target].fit_transform(X_train)
            X_test_scaled = self.scalers[target].transform(X_test)

            # Train ensemble model
            rf_model = RandomForestRegressor(n_estimators=100, random_state=42)
            gb_model = GradientBoostingRegressor(n_estimators=100, random_state=42)

            rf_model.fit(X_train_scaled, y_train)
            gb_model.fit(X_train_scaled, y_train)

            # Combine predictions (ensemble)
            rf_pred = rf_model.predict(X_test_scaled)
            gb_pred = gb_model.predict(X_test_scaled)
            ensemble_pred = (rf_pred + gb_pred) / 2

            # Store the better performing individual model
            rf_score = r2_score(y_test, rf_pred)
            gb_score = r2_score(y_test, gb_pred)
            ensemble_score = r2_score(y_test, ensemble_pred)

            if ensemble_score >= max(rf_score, gb_score):
                self.models[target] = {'rf': rf_model, 'gb': gb_model, 'type': 'ensemble'}
                best_score = ensemble_score
            elif rf_score > gb_score:
                self.models[target] = rf_model
                best_score = rf_score
            else:
                self.models[target] = gb_model
                best_score = gb_score

            mae = mean_absolute_error(y_test, ensemble_pred)
            results[target] = {'r2_score': best_score, 'mae': mae}

            logger.info(f"{target}: R² = {best_score:.3f}, MAE = {mae:.3f}")

        return results

    def predict_missing_values(self, df: pd.DataFrame, confidence_threshold: float = 0.7) -> pd.DataFrame:
        """Predict missing values in LCA data"""
        df_filled = df.copy()
        df_processed = self.prepare_features(df_filled)

        # Prepare features for prediction
        X = df_processed[self.feature_columns].fillna(0)

        predictions = {}
        confidence_scores = {}

        for target in self.target_columns:
            if target not in self.models:
                continue

            # Scale features
            X_scaled = self.scalers[target].transform(X)

            # Make predictions
            if isinstance(self.models[target], dict) and self.models[target]['type'] == 'ensemble':
                rf_pred = self.models[target]['rf'].predict(X_scaled)
                gb_pred = self.models[target]['gb'].predict(X_scaled)
                pred = (rf_pred + gb_pred) / 2

                # Calculate confidence based on prediction agreement
                confidence = 1 - np.abs(rf_pred - gb_pred) / (np.abs(rf_pred) + np.abs(gb_pred) + 1e-8)
            else:
                pred = self.models[target].predict(X_scaled)
                confidence = np.ones(len(pred)) * 0.8  # Default confidence for single models

            predictions[target] = pred
            confidence_scores[target] = confidence

        # Fill missing values with predictions
        for target in self.target_columns:
            if target in predictions:
                mask = df_filled[target].isna()
                high_confidence_mask = confidence_scores[target] >= confidence_threshold

                # Only fill values where we have high confidence
                fill_mask = mask & high_confidence_mask
                df_filled.loc[fill_mask, target] = predictions[target][fill_mask]
                df_filled.loc[fill_mask, f'{target}_predicted'] = True
                df_filled.loc[fill_mask, f'{target}_confidence'] = confidence_scores[target][fill_mask]

        return df_filled

    def calculate_circularity_metrics(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate circularity indicators"""
        df_circularity = df.copy()

        # Circularity score (0-1)
        if 'recycled_content_percent' in df_circularity.columns:
            df_circularity['circularity_score'] = df_circularity['recycled_content_percent'] / 100
        else:
            df_circularity['circularity_score'] = 0

        # Resource efficiency (output/input)
        if 'primary_material_kg' in df_circularity.columns:
            df_circularity['resource_efficiency'] = 1 / df_circularity['primary_material_kg']
        else:
            df_circularity['resource_efficiency'] = 1

        # Carbon footprint reduction from recycling
        if 'co2_emissions_kg_kg' in df_circularity.columns and 'recycled_content_percent' in df_circularity.columns:
            # Typical CO2 reduction from recycling (aluminum: ~95%, copper: ~85%)
            recycling_co2_factor = df_circularity['metal_type'].map({
                'aluminum': 0.95,
                'copper': 0.85,
                'steel': 0.75
            }).fillna(0.8)

            primary_co2 = df_circularity['co2_emissions_kg_kg']
            recycled_portion = df_circularity['recycled_content_percent'] / 100

            # Calculate avoided emissions
            df_circularity['co2_avoided_kg_kg'] = primary_co2 * recycled_portion * recycling_co2_factor
            df_circularity['co2_net_kg_kg'] = primary_co2 - df_circularity['co2_avoided_kg_kg']

        return df_circularity

    def save_models(self, filepath: str = "lca_models.joblib"):
        """Save trained models"""
        model_data = {
            'models': self.models,
            'scalers': self.scalers,
            'encoders': self.encoders,
            'feature_columns': self.feature_columns,
            'target_columns': self.target_columns
        }
        joblib.dump(model_data, filepath)
        logger.info(f"Models saved to {filepath}")

    def load_models(self, filepath: str = "lca_models.joblib"):
        """Load trained models"""
        model_data = joblib.load(filepath)
        self.models = model_data['models']
        self.scalers = model_data['scalers']
        self.encoders = model_data['encoders']
        self.feature_columns = model_data['feature_columns']
        self.target_columns = model_data['target_columns']
        logger.info(f"Models loaded from {filepath}")

def create_enhanced_dataset() -> pd.DataFrame:
    """Create enhanced dataset with more realistic variations"""
    base_df = pd.read_csv("lca_processes_dataset.csv")

    # Add variations to create more training data
    enhanced_data = []

    for _, row in base_df.iterrows():
        # Original record
        enhanced_data.append(row.to_dict())

        # Create variations with noise
        for i in range(3):
            variation = row.to_dict()

            # Add realistic variations (±20% for most parameters)
            noise_factor = np.random.normal(1, 0.1)
            for col in ['energy_input_mj_kg', 'electricity_kwh_kg', 'co2_emissions_kg_kg', 'water_usage_l_kg']:
                if col in variation:
                    variation[col] = variation[col] * max(0.1, noise_factor)

            # Vary recycled content
            if 'recycled_content_percent' in variation:
                variation['recycled_content_percent'] = max(0, min(100,
                    variation['recycled_content_percent'] + np.random.normal(0, 10)))

            enhanced_data.append(variation)

    return pd.DataFrame(enhanced_data)

if __name__ == "__main__":
    # Create enhanced dataset
    logger.info("Creating enhanced dataset...")
    enhanced_df = create_enhanced_dataset()
    enhanced_df.to_csv("enhanced_lca_dataset.csv", index=False)
    logger.info(f"Enhanced dataset created with {len(enhanced_df)} records")

    # Train models
    data_filler = LCADataFiller()
    results = data_filler.train_models(enhanced_df)

    # Save models
    data_filler.save_models()

    # Test prediction on sample data with missing values
    test_data = enhanced_df.sample(10).copy().reset_index(drop=True)
    # Introduce missing values
    test_data.loc[0:3, 'energy_input_mj_kg'] = np.nan
    test_data.loc[0:5, 'co2_emissions_kg_kg'] = np.nan

    logger.info("Testing predictions on data with missing values...")
    filled_data = data_filler.predict_missing_values(test_data)

    # Calculate circularity metrics
    circularity_data = data_filler.calculate_circularity_metrics(filled_data)
    circularity_data.to_csv("test_predictions_with_circularity.csv", index=False)

    logger.info("ML Data Filler training completed!")
    logger.info("Model performance summary:")
    for target, metrics in results.items():
        logger.info(f"{target}: R² = {metrics['r2_score']:.3f}, MAE = {metrics['mae']:.3f}")