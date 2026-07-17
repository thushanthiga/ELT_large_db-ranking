import logging
from typing import Dict
from models import TableScore

logger = logging.getLogger(__name__)

class LoadStrategy:
    """Determines the data load strategy based on final classification and scores."""
    
    def __init__(self, score_engine):
        self.score_engine = score_engine
        
    def determine(self):
        """Updates the load_strategy property of the TableScores."""
        logger.info("Determining load strategies...")
        for score_obj in self.score_engine.scores.values():
            if score_obj.classification == "Ignore":
                score_obj.load_strategy = "Ignore"
            elif score_obj.classification == "Dimension":
                # Dimensions are often snapshot unless huge
                if score_obj.growth_score > 50:
                    score_obj.load_strategy = "Incremental ELT"
                else:
                    score_obj.load_strategy = "Snapshot"
            elif score_obj.classification == "Critical Fact":
                # Facts are almost always incremental
                score_obj.load_strategy = "Incremental ELT"
            elif score_obj.update_frequency_score > 60:
                score_obj.load_strategy = "Incremental ELT"
            elif score_obj.final_score > 60:
                score_obj.load_strategy = "Snapshot"
            else:
                score_obj.load_strategy = "Full Refresh"
