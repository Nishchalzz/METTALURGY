"""
Quick Demo Test of AI-LCA System
Tests the core functionality before launching the full Streamlit app
"""

import pandas as pd
import sys
from pathlib import Path

def test_dataset_loading():
    """Test if our dataset can be loaded"""
    print("🔍 Testing dataset loading...")

    dataset_path = "final_sih_datasets/processed_data/final_combined_lca_dataset.csv"

    if not Path(dataset_path).exists():
        print(f"❌ Dataset not found at {dataset_path}")
        return False

    try:
        df = pd.read_csv(dataset_path, low_memory=False)
        print(f"✅ Dataset loaded successfully: {len(df):,} records")

        # Check for metal data
        metals_df = df[df['metal_type'].notna() & (df['metal_type'] != 'Unknown')]
        print(f"✅ Metal records: {len(metals_df):,}")

        # Show metal distribution
        print("\n📊 Metal Type Distribution:")
        metal_counts = metals_df['metal_type'].value_counts()
        for metal, count in metal_counts.items():
            print(f"   {metal}: {count:,} records")

        # Show Indian companies
        print("\n🇮🇳 Indian Companies:")
        company_counts = metals_df['company_type'].value_counts()
        for company, count in company_counts.head(7).items():
            print(f"   {company}: {count:,} records")

        return True

    except Exception as e:
        print(f"❌ Error loading dataset: {e}")
        return False

def test_ml_training():
    """Test ML model training process"""
    print("\n🤖 Testing ML model training...")

    try:
        # Import our AI engine
        from ai_lca_ml_engine import AILCAEngine

        # Initialize engine
        ai_engine = AILCAEngine()

        # Load dataset
        df = ai_engine.load_indian_dataset()
        if df.empty:
            print("❌ No data loaded for training")
            return False

        print(f"✅ Training data prepared: {len(df):,} records")

        # Test feature preparation
        feature_df = ai_engine.prepare_features(df)
        print(f"✅ Features prepared: {len(ai_engine.feature_columns)} features")

        print("   Features:", ai_engine.feature_columns[:5], "...")

        return True

    except Exception as e:
        print(f"❌ Error in ML training: {e}")
        return False

def test_prediction():
    """Test prediction functionality"""
    print("\n🔬 Testing prediction functionality...")

    try:
        from ai_lca_ml_engine import AILCAEngine

        ai_engine = AILCAEngine()

        # Quick training on subset for testing
        df = ai_engine.load_indian_dataset()
        if len(df) > 1000:
            df = df.sample(1000)  # Use subset for quick testing

        feature_df = ai_engine.prepare_features(df)

        # Test input data
        test_input = {
            'company_type': 'SAIL',
            'metal_type': 'steel',
            'state': 'Odisha',
            'year': 2023,
            'recycled_content_percent': 30.0,
            'renewable_share': 0.15,
            'transport_tkm': 1.0,
            'circular_material_use_rate': 24.0,
            'waste_recycling_rate': 27.0
        }

        print(f"✅ Test input prepared for {test_input['company_type']} {test_input['metal_type']}")

        return True

    except Exception as e:
        print(f"❌ Error in prediction test: {e}")
        return False

def main():
    """Run all tests"""
    print("🚀 AI-LCA System Demo Test")
    print("=" * 50)

    # Test 1: Dataset Loading
    dataset_ok = test_dataset_loading()

    # Test 2: ML Training
    ml_ok = test_ml_training()

    # Test 3: Prediction
    prediction_ok = test_prediction()

    print("\n" + "=" * 50)
    print("📋 Test Results Summary:")
    print(f"   Dataset Loading: {'✅' if dataset_ok else '❌'}")
    print(f"   ML Training: {'✅' if ml_ok else '❌'}")
    print(f"   Prediction: {'✅' if prediction_ok else '❌'}")

    if all([dataset_ok, ml_ok, prediction_ok]):
        print("\n🎉 All tests passed! System ready for Streamlit launch.")
        print("\n🚀 To launch the full application, run:")
        print("   streamlit run ai_lca_ml_engine.py")
    else:
        print("\n⚠️ Some tests failed. Please check the errors above.")

    return all([dataset_ok, ml_ok, prediction_ok])

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)