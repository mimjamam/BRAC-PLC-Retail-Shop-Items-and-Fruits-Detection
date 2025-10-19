from odoo import models, fields, api
from odoo.exceptions import UserError
import base64
import io
import logging

_logger = logging.getLogger(__name__)

# Gemini API Configuration
GEMINI_API_KEY = "AIzaSyB2ayA5ZhW-oEVpYESFWYNR-aEEi2AbpXg"


class AIImage(models.Model):
    _name = 'ai.image'
    _description = 'AI Object & Food Classifier'

    name = fields.Char(string='Name', required=True)
    image_1920 = fields.Image(string='Image', max_width=1920, max_height=1920)
    classification_result = fields.Char(string='Classification Result', readonly=True)
    confidence_score = fields.Float(string='Confidence Score (%)', readonly=True, digits=(5, 2))
    classification_date = fields.Datetime(string='Classification Date', readonly=True)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('classified', 'Classified')
    ], string='Status', default='draft', readonly=True)

    def _classify_image(self, image):
        """Classify image using Google Gemini API."""
        try:
            import google.generativeai as genai
            
            # Configure and initialize Gemini API
            genai.configure(api_key=GEMINI_API_KEY)
            model = genai.GenerativeModel('gemini-2.5-flash')
            
            # Convert to JPEG bytes
            img_bytes = io.BytesIO()
            image.save(img_bytes, format='JPEG', quality=95)
            jpeg_data = img_bytes.getvalue()
            
            # Create prompt for classification
            prompt = """Analyze this image and identify the main object or food item.
        
Provide only the GENERAL category name in ONE word or simple phrase.
Do NOT include colors, varieties, or descriptive adjectives.

Examples:
- If you see white rice or brown rice, just say: rice
- If you see red apple or green apple, just say: apple
- If you see cherry tomato or beefsteak tomato, just say: tomato

Just respond with the general category name only, nothing else."""
            
            # Generate content with Gemini API
            image_part = {"mime_type": "image/jpeg", "data": jpeg_data}
            response = model.generate_content([prompt, image_part])
            
            # Check response
            if not response.text:
                return {"Error": "Empty response from Gemini API"}
            
            # Clean and return result
            result_text = response.text.strip().replace('*', '').replace('-', '').strip()
            return {result_text: 1.0} if result_text else {"Error": "Empty classification result"}
                
        except Exception as e:
            _logger.error(f'Gemini API error: {str(e)}')
            return {"Error": str(e)}
    
    def action_classify_fruit(self):
        """Classify the uploaded image (any object or food item) using Google Gemini API"""
        self.ensure_one()
        
        if not self.image_1920:
            raise UserError('Please upload an image first!')
        
        try:
            from PIL import Image
            
            # Decode and open image
            image_data = base64.b64decode(self.image_1920)
            image = Image.open(io.BytesIO(image_data))
            
            # Convert to RGB (handle transparency and palette modes)
            if image.mode in ('RGBA', 'LA'):
                background = Image.new('RGB', image.size, (255, 255, 255))
                background.paste(image, mask=image.split()[-1])
                image = background
            elif image.mode == 'P' and 'transparency' in image.info:
                image = image.convert('RGBA')
                background = Image.new('RGB', image.size, (255, 255, 255))
                background.paste(image, mask=image.split()[-1])
                image = background
            elif image.mode != 'RGB':
                image = image.convert('RGB')
            
            # Call classification
            result = self._classify_image(image)
            
            # Handle errors
            if "Error" in result:
                raise UserError(f'Classification failed: {result["Error"]}')
            
            # Extract result
            predicted_fruit = list(result.keys())[0]
            confidence = list(result.values())[0] * 100
            
            # Update record
            self.write({
                'classification_result': predicted_fruit,
                'confidence_score': confidence,
                'classification_date': fields.Datetime.now(),
                'state': 'classified'
            })
            
            # Show notification
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Classification Complete',
                    'message': f'Detected: {predicted_fruit} (Confidence: {confidence:.2f}%)',
                    'type': 'success',
                    'sticky': False,
                }
            }
            
        except UserError:
            raise
        except Exception as e:
            raise UserError(f'Classification failed: {str(e)}')
    
    def action_reset(self):
        """Reset the classification"""
        self.ensure_one()
        self.write({
            'classification_result': False,
            'confidence_score': 0.0,
            'classification_date': False,
            'state': 'draft'
        })
