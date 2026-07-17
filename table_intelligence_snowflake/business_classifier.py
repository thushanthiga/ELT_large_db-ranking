import re
import logging
from typing import Dict, Tuple
from models import TableMetadata

logger = logging.getLogger(__name__)

class BusinessClassifier:
    """Classifies tables into business domains based on keywords and heuristics."""
    
    DOMAINS = {
        'Sales': ['sale', 'order', 'invoice', 'cart', 'checkout', 'payment', 'transaction', 'return', 'refund', 'rma'],
        'Finance': ['account', 'ledger', 'balance', 'tax', 'currency', 'budget', 'expense', 'settlement', 'reconciliation', 'clearing', 'payout'],
        'Inventory': ['stock', 'inventory', 'warehouse', 'movement', 'bin', 'location'],
        'Procurement': ['procurement', 'purchase', 'purchasing', 'supplier', 'vendor', 'po_', 'receipt'],
        'CRM': ['customer', 'lead', 'contact', 'opportunity', 'ticket', 'support'],
        'HR': ['employee', 'staff', 'payroll', 'salary', 'department', 'attendance', 'leave', 'vacation', 'benefit', 'timesheet', 'roster', 'bonus', 'recruitment'],
        'Manufacturing': ['bom', 'production', 'routing', 'work_order', 'machine'],
        'Security': ['role', 'permission', 'policy', 'token', 'auth', 'oauth', 'credential'],
        'Audit': ['audit', 'history', 'log', 'trace', 'activity'],
        'Configuration': ['config', 'setting', 'option', 'preference', 'setup'],
        'Jewelry': ['jewelry', 'jewel', 'ring', 'necklace', 'gem', 'diamond', 'gold', 'silver'],
    }
    
    def __init__(self, catalog):
        self.catalog = catalog
        try:
            from sentence_transformers import SentenceTransformer, util
            self.util = util
            logger.info("Loading lightweight NLP model...")
            self.model = SentenceTransformer('all-MiniLM-L6-v2')
            self.domain_embeddings = {}
            for domain, keywords in self.DOMAINS.items():
                domain_text = domain + " " + " ".join(keywords)
                self.domain_embeddings[domain] = self.model.encode(domain_text, convert_to_tensor=True)
            self.nlp_enabled = True
        except ImportError:
            logger.warning("sentence-transformers not installed. Falling back to keyword matching only.")
            self.nlp_enabled = False
        
    def _detect_domain(self, table: TableMetadata) -> Tuple[str, float]:
        """Scores a table against domains and returns the highest match and score (0-100)."""
        best_domain = "Unknown"
        max_score = 0.0
        
        search_text = f"{table.schema_name} {table.table_name} {table.comments or ''}".lower()
        search_text = search_text.replace('_', ' ')
        
        # Extract module prefix (e.g., 'jewelry' from 'jewelry_sales_orders')
        module_prefix = ""
        if '_' in table.table_name:
            module_prefix = table.table_name.split('_')[0].lower()
        
        col_names = " ".join([c.name.lower() for c in table.columns])
        col_names = col_names.replace('_', ' ')
        
        table_text_for_nlp = f"{search_text} {col_names}"
        table_embedding = None
        if self.nlp_enabled:
            table_embedding = self.model.encode(table_text_for_nlp, convert_to_tensor=True)
        
        for domain, keywords in self.DOMAINS.items():
            score = 0
            
            # 1. Module Prefix Boost (Strongest Signal)
            if module_prefix and (module_prefix == domain.lower() or module_prefix in keywords):
                score += 150  # Overrides most other signals if the table is explicitly in this module
                
            # 2. NLP Semantic Similarity Score
            if self.nlp_enabled:
                similarity = self.util.cos_sim(table_embedding, self.domain_embeddings[domain]).item()
                # Base score from semantic similarity (up to 100)
                score += max(0, similarity * 100)
                
            # 3. Exact Keyword Match Boosting
            for kw in keywords:
                # Weighted matching: table name hit is worth more than column name hit
                if re.search(r'\b' + kw + r'\b', search_text):
                    score += 40
                if re.search(r'\b' + kw + r'\b', col_names):
                    score += 15
            
            if score > max_score:
                max_score = score
                best_domain = domain
                
        # Cap at 100
        return best_domain, min(100.0, max_score)
        
    def classify(self) -> Dict[str, Dict]:
        """Classifies all tables and returns a dict mapping table full_name to domain and score."""
        logger.info("Classifying business domains...")
        results = {}
        for full_name, table in self.catalog.tables.items():
            domain, score = self._detect_domain(table)
            results[full_name] = {
                'domain': domain,
                'score': score
            }
        return results
