README

1. PROJECT INFORMATION

Project Title: FreshKeeper: A Smart Food Management System
Group Number:  15
Group Members: Liang Xiaohan  DSC2509029
               Hoo Shu Zhen   DSC2509073
               Lim Xin Yu     DSC2509074
               Lau Kae Qi     DSC2509079


2. PROJECT OVERVIEW

FreshKeeper is a smart fridge assistant designed to help users manage their
food inventory and reduce food waste. Users can add food items by uploading
photos for AI-based food recognition and freshness detection, or manually
entering food information. The system estimates the remaining shelf life of
each food item based on its freshness level and storage method, and organizes
the items into different freshness zones. It also provides recipe
recommendations for food items that are nearing expiry and displays statistics
to help users monitor their food consumption and waste.


3. SYSTEM REQUIREMENTS

Python Version:     Python 3.11-3.13
TensorFlow Version: TensorFlow 2.21.0
Operating System:   Windows 10 / Windows 11


4. INSTALLATION INSTRUCTIONS

Open a terminal in the folder that contains requirements.txt, then run:

    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt


5. HOW TO RUN

    cd FreshKeeper
    python main.py


6. USER GUIDE

Step 1: Start the application
Install the required packages (section 4), then run the program (section 5).

Step 2: Add food
- Click the Add Food tab.
- To use AI recognition, click Choose Food Photo, then Recognize Photo.
- Review the predicted food and freshness result, and choose the storage
  method. Then click Add to Refrigerator.
- If the food cannot be recognized, select it from Manual Entry and add it
  manually.
- Click Clear to reset the form.

Step 3: Manage refrigerator items
- Open the Refrigerator Overview tab to view the food, storage method,
  spoilage score, remaining days and status.
- Use + 1 Day, + 3 Days or Reset Date to simulate time.
- Select an item and click Eaten or Wasted to record its status.
- Items added by photo can be rescanned with a new photo of the same food.

Step 4: Recipes and statistics
- Open the Recipe Recommendations tab and click Find Recipes or Plan My Meals
  to see suggestions based on the current inventory.
- Open the Statistics tab to view food counts by freshness zone, eaten and
  wasted food, and the waste rate.


7. RECOMMENDED DEMO FLOW

1. Open the Add Food tab. Choose sample_images/tomato_fresh.jpg and click
   Recognize Photo. Select Refrigerator as the storage method and add it.
2. Add Milk manually and keep Refrigerator as the storage method.
3. Open the Refrigerator Overview tab, click + 3 Days, and show how the
   remaining days and food status update.
4. Open the Recipe Recommendations tab and click Find Recipes.
5. Go back to the Refrigerator Overview tab. Mark one item as Eaten and
   another as Wasted.
6. Open the Statistics tab to show the updated charts and waste rate.


8. FOOD RECOGNITION MODEL

The model looks at one food photo and predicts two things: the food type and
its freshness level.

Dataset:
We used the AgriFreshNET dataset. It covers 8 foods: banana, bittermelon,
cucumber, eggplant, orange, papaya, pineapple and tomato. Each food has three
freshness levels: fresh, semi-fresh and rotten. We split the photos into 70%
training, 15% validation and 15% test.

Model structure:
The backbone is MobileNetV2, pre-trained on ImageNet. We added two output
layers, one for food type (8 classes) and one for freshness (3 classes).
Photos are resized to 224 x 224.

Training:
Stage 1: We froze the backbone and trained only the new layers.
Stage 2: We kept the first 100 backbone layers frozen and fine-tuned the rest
with a small learning rate.

Test results (2,124 test photos):
Food type accuracy: 100%
Freshness accuracy: 95.0%
Correct by freshness level: fresh 92.9%, semi-fresh 95.9%, rotten 96.2%
Most mistakes are between neighbouring levels, such as fresh and semi-fresh.

The training curve and confusion matrices are in FreshKeeper/assets.


9. FRESHNESS ESTIMATION ALGORITHM

The algorithm turns the model result into a spoilage score, the days left and
a freshness zone. The score goes from 0 (fresh) to 1 (rotten). Food with a
score of 0.8 or above should be thrown away.

Step 1: Spoilage score from a photo
Score = 0.5 x P(semi-fresh) + 1.0 x P(rotten)
Food added by hand starts at 0.

Step 2: Daily spoilage rate
Rate = 0.8 / shelf life in days
The shelf life depends on the food and the storage method.

Step 3: Score today
Score today = last scan score + rate x days since the last scan
The score never goes above 1.

Step 4: Days left
Days left = (0.8 - score today) / rate
The result never goes below 0.

Step 5: Freshness zone
Fresh: more than 3 days left
Eat within 3 days: more than 1 day and up to 3 days left
Expected to expire today: 1 day or less left
Recommended to throw away: no days left, or a score of 0.8 or above

Step 6: Rescan
New score = 0.7 x photo score + 0.3 x score today
The new photo counts more, but the time estimate still helps.

Example: tomatoes in the fridge (shelf life of 6 days)
Tomato A has a score of 0.05, so it has 5.6 days left.
Tomato B has a score of 0.50, so it has only 2.3 days left.
After 1 day, the score of Tomato B is 0.63, with 1.3 days left.
If a new photo then gives 0.70, the new score is 0.68, with 0.9 days left.

If the food type confidence is below 60%, the program asks the user to confirm.


10. RECIPE RECOMMENDATION

1. Open the Recipe Recommendations tab.
2. Click Find Recipes. The system will recommend up to three suitable recipes
   based on the food in your fridge.
3. Check the ingredients that should be used soon, any missing ingredients, the
   cooking time and the cooking instructions.
4. Click Plan My Meals. The system will suggest up to three dishes to help you
   use as many near-expiry ingredients as possible.

Notes:
- Add food items to the inventory before using these features.
- Recommendations focus on food with three days or less before expiry.
- Food marked for disposal is excluded from recommendations.


11. KNOWN LIMITATIONS

Food recognition:
- The model can only recognize 8 foods. Other foods must be added by hand.
- Lighting, background and blurry photos can affect the result.

Recipe recommendation:
- Recipe recommendations are limited to the 50 available recipes.
- Required ingredient quantities are not considered.
- Some recommended recipes may require additional ingredients.
- Basic cooking staples are assumed to be available.


12. DATA AND CODE REFERENCES

12.1 Food Shelf-Life Data Sources
1. USDA FoodKeeper.
   https://www.foodsafety.gov/keep-food-safe/foodkeeper-app
2. Pantry Professor. Food Storage Times.
   https://pantryprofessor.com/food-storage/

12.2 Image Dataset
1. AgriFreshNET. Mendeley Data. License: CC BY 4.0.
   https://data.mendeley.com/datasets/42m5tb7yv9/1

12.3 Model Reference
1. TensorFlow. Transfer learning and fine-tuning (MobileNetV2).
   https://www.tensorflow.org/tutorials/images/transfer_learning


13. TRAINING CODE INFORMATION

Training Notebook: FreshKeeper/training/train_model.ipynb
Model Training Environment: Linux server with an NVIDIA GPU, TensorFlow 2.21.0

main.py does not retrain the model. It loads the trained model from
FreshKeeper/model/fridge_model.keras.
