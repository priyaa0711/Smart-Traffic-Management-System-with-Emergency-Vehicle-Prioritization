# Emergency Vehicle Detection Model

## Model Information
- **Type**: YOLOv11 Nano
- **Classes**: 3 (ambulance, fire_truck, police_car)
- **Training Dataset**: 20,000 emergency vehicle images
- **Platform**: Trained on Google Colab GPU

## Files Included
- `best.pt` - Best performing model (use this one)
- `last.pt` - Final epoch model
- `data.yaml` - Dataset configuration

## How to Use in VSCode

1. Copy `best.pt` to your project folder
2. Update your detection.py:

```python
from ultralytics import YOLO

# Load your trained model
model = YOLO('best.pt')

def detect_emergency_vehicles(frame):
    results = model(frame, verbose=False)
    
    for r in results:
        for box in r.boxes:
            cls_id = int(box.cls[0])
            confidence = float(box.conf[0])
            
            # Classes: 0=ambulance, 1=fire_truck, 2=police_car
            if confidence > 0.5:
                return True
    
    return False
```

## Model Performance
Check the validation results from training for accuracy metrics.

Trained on Google Colab - Ready for deployment!
