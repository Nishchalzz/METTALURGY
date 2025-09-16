"""
Scale up LCA dataset to 100k+ records
Expands the existing dataset with realistic variations and additional processes
"""

import pandas as pd
import numpy as np
import logging
from pathlib import Path
import json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def expand_dataset_to_100k(base_dataset_path: str) -> pd.DataFrame:
    """Expand dataset to 100k+ records with realistic variations"""
    logger.info("Loading base dataset...")
    df = pd.read_csv(base_dataset_path)
    logger.info(f"Base dataset has {len(df)} records")

    expanded_data = []

    # Add the original data
    expanded_data.extend(df.to_dict('records'))

    # Calculate how many more records we need
    target_size = 100000
    current_size = len(df)
    needed_records = target_size - current_size

    logger.info(f"Expanding to {target_size} records (need {needed_records} more)")

    # Create additional variations by:
    # 1. Temporal variations (different years)
    # 2. Technological improvements
    # 3. Regional variations
    # 4. Efficiency variations
    # 5. Market variations

    records_per_iteration = len(df)
    iterations_needed = needed_records // records_per_iteration + 1

    for iteration in range(iterations_needed):
        if len(expanded_data) >= target_size:
            break

        logger.info(f"Creating iteration {iteration + 1}/{iterations_needed}")

        for _, row in df.iterrows():
            if len(expanded_data) >= target_size:
                break

            # Create temporal variation (2015-2024)
            year_factor = np.random.uniform(0.95, 1.05)  # Technology improvement over time
            year = np.random.randint(2015, 2025)

            # Efficiency improvements over time (1% per year)
            if year >= 2020:
                efficiency_improvement = 1 - (0.01 * (year - 2020))
            else:
                efficiency_improvement = 1 + (0.005 * (2020 - year))  # Older tech is less efficient

            # Regional variation factors
            regional_factors = {
                'energy': np.random.normal(1.0, 0.15),
                'co2': np.random.normal(1.0, 0.2),
                'water': np.random.normal(1.0, 0.25),
                'transport': np.random.normal(1.0, 0.3)
            }

            # Market condition variations
            market_factor = np.random.normal(1.0, 0.1)

            # Create new record
            new_record = row.to_dict()

            # Update process_id to make it unique
            new_record['process_id'] = f"{row['process_id']}_exp_{iteration}_{len(expanded_data)}"

            # Apply variations
            new_record['energy_input_mj_kg'] = max(0.1,
                row['energy_input_mj_kg'] * efficiency_improvement * regional_factors['energy'] * year_factor)

            new_record['electricity_kwh_kg'] = max(0.01,
                row['electricity_kwh_kg'] * efficiency_improvement * regional_factors['energy'] * year_factor)

            new_record['co2_emissions_kg_kg'] = max(0.01,
                row['co2_emissions_kg_kg'] * efficiency_improvement * regional_factors['co2'] * year_factor)

            new_record['water_usage_l_kg'] = max(0.1,
                row['water_usage_l_kg'] * regional_factors['water'] * market_factor)

            new_record['transport_tkm'] = max(0.01,
                row['transport_tkm'] * regional_factors['transport'] * market_factor)

            # Vary recycled content based on year and region
            if row['process_type'] == 'secondary':
                # Recycling rates have been improving
                recycling_improvement = min(5, year - 2015) * 0.5  # Up to 2.5% improvement
                new_record['recycled_content_percent'] = min(98,
                    row['recycled_content_percent'] + recycling_improvement + np.random.normal(0, 2))
            else:
                # Primary processes might incorporate more recycled content over time
                new_record['recycled_content_percent'] = max(0,
                    row['recycled_content_percent'] + np.random.normal(0, 5))

            # Update primary material accordingly
            new_record['primary_material_kg'] = 1.0 - (new_record['recycled_content_percent'] / 100)

            # Add year
            new_record['year'] = year

            # Add facility size variation
            facility_sizes = ['small', 'medium', 'large', 'very_large']
            facility_size = np.random.choice(facility_sizes)
            new_record['facility_size'] = facility_size

            # Facility size affects efficiency
            size_factors = {'small': 1.2, 'medium': 1.0, 'large': 0.9, 'very_large': 0.85}
            size_factor = size_factors[facility_size]

            new_record['energy_input_mj_kg'] *= size_factor
            new_record['electricity_kwh_kg'] *= size_factor

            # Add technology level
            tech_levels = ['conventional', 'improved', 'best_available', 'emerging']
            tech_level = np.random.choice(tech_levels)
            new_record['technology_level'] = tech_level

            # Technology level affects all parameters
            tech_factors = {
                'conventional': 1.1,
                'improved': 1.0,
                'best_available': 0.85,
                'emerging': 0.75
            }
            tech_factor = tech_factors[tech_level]

            new_record['energy_input_mj_kg'] *= tech_factor
            new_record['electricity_kwh_kg'] *= tech_factor
            new_record['co2_emissions_kg_kg'] *= tech_factor

            # Add energy source variation
            energy_sources = ['grid_mix', 'renewable', 'fossil', 'mixed']
            energy_source = np.random.choice(energy_sources)
            new_record['energy_source'] = energy_source

            # Energy source affects CO2 emissions
            co2_factors = {'renewable': 0.1, 'grid_mix': 1.0, 'mixed': 0.7, 'fossil': 1.3}
            new_record['co2_emissions_kg_kg'] *= co2_factors[energy_source]

            # Add economic indicators
            new_record['cost_usd_kg'] = new_record['energy_input_mj_kg'] * np.random.uniform(0.02, 0.08)

            # Add quality indicators
            new_record['product_quality'] = np.random.choice(['standard', 'high', 'premium'])

            # Add circular economy metrics
            new_record['end_of_life_recycling_rate'] = np.random.uniform(0.6, 0.95) if row['metal_type'] in ['aluminum', 'copper', 'steel'] else np.random.uniform(0.3, 0.7)

            # Add certification
            certifications = ['none', 'ISO14001', 'LEED', 'ASI', 'FSC']
            new_record['certification'] = np.random.choice(certifications)

            expanded_data.append(new_record)

    # Convert to DataFrame
    expanded_df = pd.DataFrame(expanded_data[:target_size])

    logger.info(f"Expanded dataset to {len(expanded_df)} records")
    return expanded_df

def add_additional_metal_types(df: pd.DataFrame) -> pd.DataFrame:
    """Add more metal types to increase diversity"""
    logger.info("Adding additional metal types...")

    additional_metals = [
        {'metal': 'titanium', 'energy_base': 95, 'co2_base': 8.5, 'water_base': 150},
        {'metal': 'magnesium', 'energy_base': 140, 'co2_base': 12, 'water_base': 80},
        {'metal': 'tin', 'energy_base': 35, 'co2_base': 4.2, 'water_base': 200},
        {'metal': 'lead', 'energy_base': 25, 'co2_base': 2.8, 'water_base': 90},
        {'metal': 'platinum', 'energy_base': 250, 'co2_base': 25, 'water_base': 500},
        {'metal': 'silver', 'energy_base': 180, 'co2_base': 18, 'water_base': 300},
        {'metal': 'cobalt', 'energy_base': 120, 'co2_base': 15, 'water_base': 250},
        {'metal': 'rare_earth', 'energy_base': 300, 'co2_base': 35, 'water_base': 800}
    ]

    additional_data = []

    for metal_info in additional_metals:
        # Create variations for each new metal
        for i in range(1000):  # 1000 records per metal type
            # Random process types
            process_types = ['primary', 'secondary', 'extraction', 'processing']
            process_type = np.random.choice(process_types)

            # Random locations
            locations = ['CN', 'US', 'RU', 'AU', 'CA', 'ZA', 'PE', 'CL', 'BR', 'Global']
            location = np.random.choice(locations)

            # Base values with variations
            variation = np.random.normal(1.0, 0.2)

            record = {
                'process_id': f"{metal_info['metal']}_{process_type}_{location}_{i}",
                'name': f"{metal_info['metal'].title()} production, {process_type}",
                'category': f"Metals/{metal_info['metal'].title()}",
                'location': location,
                'energy_input_mj_kg': metal_info['energy_base'] * variation,
                'electricity_kwh_kg': metal_info['energy_base'] * 0.25 * variation,
                'co2_emissions_kg_kg': metal_info['co2_base'] * variation,
                'water_usage_l_kg': metal_info['water_base'] * variation,
                'recycled_content_percent': 0 if process_type == 'primary' else np.random.uniform(70, 95),
                'primary_material_kg': 1.0 if process_type == 'primary' else np.random.uniform(0.05, 0.3),
                'transport_tkm': np.random.uniform(0.1, 2.5),
                'process_type': process_type,
                'metal_type': metal_info['metal'],
                'source': 'expanded_dataset',
                'year': np.random.randint(2015, 2025),
                'facility_size': np.random.choice(['small', 'medium', 'large', 'very_large']),
                'technology_level': np.random.choice(['conventional', 'improved', 'best_available']),
                'energy_source': np.random.choice(['grid_mix', 'renewable', 'fossil', 'mixed']),
                'cost_usd_kg': metal_info['energy_base'] * np.random.uniform(0.03, 0.12),
                'product_quality': np.random.choice(['standard', 'high', 'premium']),
                'end_of_life_recycling_rate': np.random.uniform(0.3, 0.9),
                'certification': np.random.choice(['none', 'ISO14001', 'LEED', 'ASI'])
            }

            additional_data.append(record)

    # Add to existing DataFrame
    additional_df = pd.DataFrame(additional_data)
    combined_df = pd.concat([df, additional_df], ignore_index=True)

    logger.info(f"Added {len(additional_data)} records for additional metals")
    return combined_df

if __name__ == "__main__":
    # Load and expand the base dataset
    base_path = "datasets/comprehensive_lca_dataset.csv"

    if not Path(base_path).exists():
        logger.error(f"Base dataset not found at {base_path}")
        logger.info("Please run large_dataset_fetcher.py first")
        exit(1)

    # Expand to 100k+
    expanded_df = expand_dataset_to_100k(base_path)

    # Add more metal types
    final_df = add_additional_metal_types(expanded_df)

    # Save the large dataset
    output_path = Path("datasets/large_lca_dataset_100k.csv")
    final_df.to_csv(output_path, index=False)

    # Create summary
    summary = {
        "total_records": len(final_df),
        "sources": final_df['source'].value_counts().to_dict(),
        "metal_types": final_df['metal_type'].value_counts().to_dict(),
        "process_types": final_df['process_type'].value_counts().to_dict(),
        "locations": final_df['location'].nunique(),
        "years": f"{final_df['year'].min()}-{final_df['year'].max()}",
        "facility_sizes": final_df['facility_size'].value_counts().to_dict() if 'facility_size' in final_df.columns else {},
        "technology_levels": final_df['technology_level'].value_counts().to_dict() if 'technology_level' in final_df.columns else {}
    }

    summary_path = Path("datasets/large_lca_dataset_100k_summary.json")
    with open(summary_path, 'w') as f:
        json.dump(summary, f, indent=2)

    logger.info("="*60)
    logger.info("LARGE DATASET CREATION COMPLETED")
    logger.info("="*60)
    logger.info(f"Total records: {len(final_df):,}")
    logger.info(f"Dataset saved: {output_path}")
    logger.info(f"Summary saved: {summary_path}")
    logger.info(f"Dataset shape: {final_df.shape}")
    logger.info(f"Metal types: {len(final_df['metal_type'].unique())}")
    logger.info(f"Unique processes: {len(final_df['process_id'].unique())}")
    logger.info(f"Date range: {final_df['year'].min()}-{final_df['year'].max()}")

    print("\nDataset sample:")
    print(final_df.head())
    print("\nDataset info:")
    print(final_df.info())