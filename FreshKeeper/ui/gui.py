
import os
import shutil
import uuid
import tkinter as tk

from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk

import config
from core import inventory, freshness, recognizer, recipe_engine
from ui import recipe_tab, stats_tab

class FridgeApp(tk.Tk):

    def __init__(self):
        super().__init__()

        self.title("FreshKeeper - Smart Refrigerator")
        self.geometry("1150x760")
        self.minsize(950, 650)

        self.preview_image = None
        self.selected_image_path = None
        self.current_prediction = None
        self.tree_item_ids = {}
        self.create_folders() 

        if not self.load_data():
            self.destroy()
            return

        self.model_available = self.load_model()  #LOAD Model
        self.recipes, self.unknown_recipes = self.load_recipes()   #LOAD Recipes and check

        self.create_notebook()

        #Create four tab
        self.build_add_tab()
        self.build_fridge_tab()
        self.build_recipe_tab()
        self.build_stats_tab()

        self.save_and_refresh()

# INITIALIZATION (load data from files, create folders, load model, load recipes)
    def create_folders(self):

        os.makedirs(config.IMAGES_DIR, exist_ok=True)
        os.makedirs(os.path.dirname(config.INVENTORY_PATH),exist_ok=True)

    def load_data(self):

        try:
            self.foods = inventory.load_foods(config.FOODS_PATH)
            self.inv = inventory.load_inventory(config.INVENTORY_PATH)

            self.inv.setdefault("sim_offset_days", 0)
            self.inv.setdefault("items", [])
            self.inv.setdefault("removed", [])

            return True

        except Exception as exc:
            messagebox.showerror("Data Loading Error",str(exc))
            return False

    def load_model(self):
            return recognizer.load_model(config.MODEL_PATH,config.LABELS_PATH)

    def load_recipes(self):

        self.recipes = recipe_engine.load_recipes(config.RECIPES_PATH)
        unknown = recipe_engine.validate_recipes(self.recipes,self.foods,recipe_engine.STAPLES)

        return self.recipes, unknown

# DATE AND FOOD FUNCTIONS （Display name,save and refresh)

    def today(self):
        return freshness.app_today(self.inv.get("sim_offset_days", 0))

    def manual_food_display_names(self):
        return sorted(
            entry.get("display_name", name)
            for name, entry in self.foods.items()
            if entry.get("recognizable") is False
        )
    
    def name_from_display(self, display):
        for name, entry in self.foods.items():
            if entry.get("display_name", name) == display:
                return name
        return None

    def display_from_name(self,name):
        entry = self.foods.get(name,{})
        return entry.get("display_name",name)

    def save_and_refresh(self):
        freshness.refresh_all(self.inv["items"],self.foods,self.today())
        inventory.save_inventory(self.inv,config.INVENTORY_PATH)

        self.refresh_fridge_tab()
        self.refresh_stats_page()

# CREATE WINDOW AND TABS

    def create_notebook(self):
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill='both',expand=1,padx=10,pady=10)
        self.add_frame = ttk.Frame(self.notebook)
        self.fridge_frame = ttk.Frame(self.notebook)
        self.recipe_frame = ttk.Frame(self.notebook)
        self.stats_frame = ttk.Frame(self.notebook)

        self.notebook.add(self.add_frame,text="Add Food")
        self.notebook.add(self.fridge_frame,text="Refrigerator Overview")
        self.notebook.add(self.recipe_frame,text="Recipe Recommendations")
        self.notebook.add(self.stats_frame,text="Statistics")

# Tab1: ADD FOOD TAB

    def build_add_tab(self):
        main_frame = ttk.Frame(self.add_frame)
        main_frame.pack(fill="both", expand=1, padx=25, pady=10)

        # Left side:Auto detect and predict
        self.photo_frame = ttk.LabelFrame(main_frame, text="Automatic Detection")
        self.photo_frame.pack(side="left", fill="both", expand=1, padx=10, pady=10)

        self.image_label = ttk.Label(self.photo_frame,text="No image selected",anchor="center")
        self.image_label.pack(fill="both", expand=1, padx=15, pady=15)

        ttk.Button(self.photo_frame,text="Choose Food Photo",command=self.choose_photo).pack(pady=5)
        ttk.Button(self.photo_frame,text="Recognize Photo",command=self.recognize_photo).pack(pady=5)

        self.prediction_label = ttk.Label(self.photo_frame,text="Model prediction: Not started",wraplength=300)
        self.prediction_label.pack(padx=15, pady=15)

        # Right side:Manually add
        info_frame = ttk.LabelFrame(main_frame, text="Manual Entry")
        info_frame.pack(side="right", fill="both", expand=1, padx=10, pady=10)

        ttk.Label(info_frame, text="Food Name:").pack(anchor="w", padx=15, pady=(20, 5))

        self.food_var = tk.StringVar()
        self.food_combo = ttk.Combobox(info_frame,textvariable=self.food_var,values=self.manual_food_display_names(),state="readonly")
        self.food_combo.pack(fill="x", padx=15, pady=5)

        ttk.Label(info_frame, text="Storage Method:").pack(anchor="w", padx=15, pady=(20, 5))

        #Set default storage method to Refrigerator
        self.storage_var = tk.StringVar(value="fridge")
        storage_frame = ttk.Frame(info_frame)
        storage_frame.pack(anchor="w", padx=15, pady=5)

        ttk.Radiobutton(storage_frame,text="Refrigerator",variable=self.storage_var,value="fridge").pack(anchor="w", pady=3)
        ttk.Radiobutton(storage_frame,text="Room Temperature",variable=self.storage_var,value="room").pack(anchor="w", pady=3)
        ttk.Radiobutton(storage_frame,text="Frozen",variable=self.storage_var,value="frozen").pack(anchor="w", pady=3)

        self.food_combo.bind("<<ComboboxSelected>>",self.set_default_storage)
        
        # Bottom page:add food and clear button
        self.status_label = ttk.Label(self.add_frame,text="Select a photo or add food manually.",foreground="blue")
        self.status_label.pack(pady=5)

        button_frame = ttk.Frame(self.add_frame)
        button_frame.pack(pady=15)

        ttk.Button(button_frame,text="Add to Refrigerator",command=self.add_food).pack(side="left", padx=8)
        ttk.Button(button_frame,text="Clear",command=self.clear_add_form).pack(side="left", padx=8)
    
    #Set the manual entry side will choose the default storage method according to the food name
    def set_default_storage(self, event=None):
        display_name = self.food_var.get()
        food_name = self.name_from_display(display_name)

        if food_name:
            default_storage = self.foods[food_name].get("default_storage", "fridge")
            if default_storage in ("fridge", "room", "frozen"):
                self.storage_var.set(default_storage)

#Add food function :Choose and preview photo
    #Step1: Choose the photo file (open the image and preview it)
    def choose_photo(self):
        file_path = filedialog.askopenfilename(
            title="Select Food Image",
            filetypes=[("Image Files", "*.jpg *.jpeg *.png *.bmp"),("All Files", "*.*")]
        )

        if not file_path:
            return

        try:
            image = Image.open(file_path)
            image.thumbnail((260, 300))

            self.preview_image = ImageTk.PhotoImage(image)

            self.image_label.config(image=self.preview_image,text="")

            self.selected_image_path = file_path
            self.current_prediction = None
            self.prediction_label.config(text="Auto prediction: Not started")
            self.status_label.config(text="Photo selected. Click Recognize Photo.")

        except Exception as exc:
            messagebox.showerror("Image Error",str(exc))

    #Step2: Recognize the photo
    def recognize_photo(self):

        if not self.selected_image_path:
            messagebox.showwarning("No Photo selected.","Please choose a food photo first.")
            return

        if not self.model_available:
            messagebox.showwarning("Model Unavailable","Please select the food name manually.")
            return

        try:
            prediction = recognizer.predict(self.selected_image_path)
            self.current_prediction = prediction
            
            predicted_name = prediction.get("food")
            confidence = prediction.get("food_conf", 0)
            probs = prediction.get("fresh_probs", {})

            if predicted_name in self.foods:
                display_name = self.display_from_name(predicted_name)
                self.food_var.set(display_name)
                self.set_default_storage()
                food_entry = self.foods[predicted_name]
                
            else:
                display_name = predicted_name
                self.food_var.set("")
                food_entry = None
                messagebox.showwarning(
                 "Food Not Found",
                 "This food is not in the food list."
                 )
                 
            storage = self.storage_var.get()
            storage_text = {"fridge": "Refrigerator","room": "Room Temperature","frozen": "Frozen",}.get(storage, storage)    

            if food_entry is None:
                shelf_text = "unavailable; food is not in foods.json"
            else:
                days_key = "room_days" if storage == "room" else "fridge_days"
                days = food_entry.get(days_key)

                if days is not None and days > 0:
                    shelf_text = f"{days} days"
                else:
                    shelf_text = "unavailable"   

            self.prediction_label.config(
                text=(
                    f"Model prediction: {display_name}\n"
                    f"Confidence: {confidence:.0%}\n"
                    f"Fresh: {probs.get('fresh', 0):.0%}, "
                    f"Semi-fresh: {probs.get('semi', 0):.0%}, "
                    f"Rotten: {probs.get('rotten', 0):.0%}\n"
                    f"Storage: {storage_text}\n"
                    f"Shelf life: {shelf_text}"
                )
            )            

            #Case: When the low confidence occur
            if freshness.needs_confirmation(prediction):
                confirmed=messagebox.askyesno("Low Confidence",f"Use the Model prediction '{display_name}'?")
                if not confirmed:
                        self.current_prediction = None
                        self.food_var.set("")
                        self.status_label.config(text="Prediction rejected. Please select a food manually.")
                        return 
                           
        except Exception as exc:
            self.current_prediction = None
            messagebox.showerror("Recognition Error",str(exc))

    # Step3: Check the storage method and fresh date
    def validate_storage(self, food_entry, storage):

        if storage not in ("fridge", "room","frozen"):
            return False

        key = "room_days" if storage == "room" else "fridge_days"
        days = food_entry.get(key, 0)

        if days is None or days <= 0:
            messagebox.showwarning(
                "Storage Not Available",
                "No valid shelf life for this storage method."
            )
            return False

        return True
    
    #Step4: Copy the image to data folder and return the relative path after recognize the photo
    def copy_image_to_datasource(self, source_path):

        if not source_path:
            return None

        extension = os.path.splitext(source_path)[1].lower()

        if extension not in (".jpg", ".jpeg", ".png", ".bmp"):
            extension = ".jpg"

        #Random assign the file name
        filename = f"{uuid.uuid4().hex}{extension}"

        #Copy the filename to data files
        destination = os.path.join(config.IMAGES_DIR,filename)
        shutil.copy2(source_path, destination)

        relative_path = os.path.join("data","images",filename)
        return relative_path.replace("\\", "/")

    #Step5: Add food to inventory 
    def add_food(self):
        #Step5.1: Check the display name and food name
        display_name = self.food_var.get().strip()
        food_name = self.name_from_display(display_name)

        if not display_name:
            messagebox.showwarning(
                "Missing Food",
                "Please select a food name."
            )
            return

        if not food_name or food_name not in self.foods:
            messagebox.showerror(
                "Invalid Food",
                "Selected food does not exist in foods.json."
            )
            return

        #Step5.2: Check the storage method and fresh date
        food_entry = self.foods[food_name]
        storage = self.storage_var.get()

        if not self.validate_storage(food_entry, storage):
            return

        prediction = self.current_prediction

        if prediction is not None and prediction.get("food") != food_name:
            prediction = None
        
        try:
            if prediction is not None :
                source = "photo"
                image_path = self.copy_image_to_datasource(self.selected_image_path)
                
            else:
                source = "manual"
                image_path = ""
                
                
            fields = freshness.new_freshness_fields(prediction,food_entry,storage,self.today())

        #Step5.3: Add food to inventory records
            record = inventory.make_record(food_name,source,storage,self.today(),image_path,fields)
            inventory.add_item(self.inv,record)
            self.save_and_refresh()
            
            messagebox.showinfo("Food Added",f"{display_name} added successfully.")
            self.clear_add_form()
        except Exception as exc:
            messagebox.showerror("Add Food Error",str(exc))

#Refresh the program to default state after add food
    def clear_add_form(self):

        self.selected_image_path = None
        self.current_prediction = None
        self.preview_image = None

        self.food_var.set("")
        self.storage_var.set("fridge")

        self.image_label.config(image="",text="No image selected")
        self.prediction_label.config(text="Model prediction: Not started")
        self.status_label.config(text="Select a photo or add food manually.")

# Tab 2: REFRIGERATOR OVERVIEW TAB
    def build_fridge_tab(self):

        date_frame = ttk.LabelFrame(self.fridge_frame,text="Date Simulation")
        date_frame.pack(fill="x",padx=20,pady=8)

        self.date_label = ttk.Label(date_frame, text="")
        self.date_label.pack(side="left",padx=15,pady=10)
        
        self.today_warning_label = ttk.Label(self.fridge_frame,text="",foreground="red")
        self.today_warning_label.pack(pady=5)
        
        #Create add simulate days button
        ttk.Button(date_frame,text="+ 1 Day",command=lambda:self.advance_days(1)).pack(side="left", padx=5)
        ttk.Button(date_frame,text="+ 3 Days",command=lambda:self.advance_days(3)).pack(side="left", padx=5)
        ttk.Button(date_frame,text="Reset Date",command=self.reset_simulation).pack(side="left", padx=5)

        #Create the overview table
        table_frame = ttk.Frame(self.fridge_frame)
        table_frame.pack(fill="both",expand=1,padx=20,pady=10)

        columns = ("name", "added", "storage", "score", "remaining", "status")

        headings = {"name": "Food","added": "Added Date","storage": "Storage","score": "Spoilage Score","remaining": "Remaining Days","status": "Status",}

        widths = {"name": 160,"added": 120,"storage": 120,"score": 120,"remaining": 120,"status": 140,}

        #Create scrolling bar
        self.food_tree = ttk.Treeview(table_frame,columns=columns,show="headings",height=15)

        for column in columns:
            self.food_tree.heading(column,text=headings[column])
            self.food_tree.column(column,width=widths[column])

        scrollbar = ttk.Scrollbar(table_frame,orient="vertical",command=self.food_tree.yview)
        scrollbar.pack(side="right",fill="y")

        self.food_tree.configure(yscrollcommand=scrollbar.set)
        self.food_tree.pack(side="left",fill="both",expand=True)

        action_frame = ttk.Frame(self.fridge_frame)
        action_frame.pack(pady=12)

        #Create remove ,rescan and refresh button and info
        ttk.Button(action_frame,text="Eaten",command=lambda: self.remove_selected_food("eaten")).pack(side="left", padx=8)
        ttk.Button(action_frame,text="Wasted",command=lambda: self.remove_selected_food("wasted")).pack(side="left", padx=8)
             
        ttk.Button(action_frame,text="Rescan Selected Food",command=self.rescan_selected_food).pack(side="left", padx=8)
        ttk.Button(action_frame,text="Refresh",command=self.save_and_refresh).pack(side="left", padx=8)

        self.fridge_status_label = ttk.Label(self.fridge_frame,text="")
        self.fridge_status_label.pack(pady=5)

    #Refresh tab
    def refresh_fridge_tab(self):

        if not hasattr(self, "food_tree"):
            return

        #Clear the old table
        for row in self.food_tree.get_children():
            self.food_tree.delete(row)

        self.tree_item_ids.clear()

        #After refresh ,show new table
        items = inventory.sorted_items(self.inv)

        today_count = sum(1 for item in items if item.get("zone") == "today")

        if today_count:
            self.today_warning_label.config(text=f"There are {today_count} food item(s) that must be eaten today.")
        else:
            self.today_warning_label.config(text="")

        for item in items:

            item_id = item.get("id")
            food_name = item.get("name", "Unknown")

            display_name = self.display_from_name(food_name)

            storage = item.get("storage", "")
            storage_display = {"fridge": "Refrigerator","room": "Room Temperature","frozen": "Frozen",}.get(storage, storage)
                        
            zone = item.get("zone", "fresh")
            zone_display = config.ZONE_NAMES.get(zone,zone)

            remaining = item.get("remaining_days", 0)
            try:
                remaining_display = f"{float(remaining):.1f}"

            except (TypeError, ValueError):
                remaining_display = str(remaining)

            score = item.get("spoilage_score", 0)
            try:
                score_display = f"{float(score):.3f}"
            except (TypeError, ValueError):
                score_display = str(score)

            row_id = self.food_tree.insert("","end",values=(display_name,item.get("added_date", ""),storage_display,score_display,remaining_display,zone_display))

            self.tree_item_ids[row_id] = item_id

            color = config.ZONE_COLORS.get(zone)

            if color:
                self.food_tree.tag_configure(zone,background=color)
                self.food_tree.item(row_id,tags=(zone,))

        self.date_label.config(text=f"Simulated Date: {self.today().isoformat()}")
        self.fridge_status_label.config(text=f"Total food items: {len(items)}")

    #Find the selected record path and get the item id
    def get_selected_record(self):

        selected = self.food_tree.selection()

        if not selected:
            messagebox.showwarning("No Selection","Please select a food item first.")
            return None

        item_id = self.tree_item_ids.get(selected[0])

        if item_id is None:
            return None

        return inventory.get_item(self.inv,item_id)

    #Remove the food
    def remove_selected_food(self,reason):
        record = self.get_selected_record()
        if record is None:
            return

        #Find the remove name and remove it from inventory
        display_name = self.display_from_name(record.get("name", ""))
        success = inventory.remove_item(self.inv,record["id"],reason,self.today())

        if success:
            self.save_and_refresh()
            messagebox.showinfo("Food Removed",f"{display_name} recorded as {reason}.")

        else:
            messagebox.showerror("Remove Error","Unable to remove this food item.")

    #Rescan the food
    def rescan_selected_food(self):
        record = self.get_selected_record()

        if record is None:
            return

        if record.get("source") == "manual":
            messagebox.showwarning("Rescan Unavailable","Manually added food cannot be rescanned.")
            return
        
        #Step1: Rechoose the photo
        image_path = filedialog.askopenfilename(
            title="Choose a New Food Photo",
            filetypes=[("Image Files", "*.jpg *.jpeg *.png *.bmp")])

        if not image_path:
            return

        #Step2: Start recognize and predict the photo
        try:
            prediction = recognizer.predict(image_path)
            original_name = record.get("name")

        #Step3: Check the predict name and original name
            if prediction.get("food") != original_name:
                messagebox.showwarning("Food Does Not Match","The new photo does not match the selected food.")
                return

        #Step4: Check the model confidence
            if freshness.needs_confirmation(prediction):
                confirmed = messagebox.askyesno("Low Confidence","Model confidence is low. Continue?")
                if not confirmed:
                    return

        #Step5: Get the food info
            food_entry = self.foods.get(original_name)

            if food_entry is None:
                messagebox.showerror("Food Error","Food does not exist in foods.json.")
                return

        #Step6: Check the inventory &refresh
            if "history" not in record:
                record["history"] = []

            today = self.today()
            freshness.rescan(record,prediction,food_entry,today)

        #Step7:Save the new image and recover the image path
            record["image_path"] = self.copy_image_to_datasource(image_path)

            self.save_and_refresh()
            messagebox.showinfo("Rescan Complete","Food freshness has been updated.")

        except Exception as exc:
            messagebox.showerror("Rescan Error",str(exc))

    # DATE SIMULATION
    def advance_days(self, days):

        self.inv["sim_offset_days"] = (self.inv.get("sim_offset_days", 0) + days)
        self.save_and_refresh()

    #Reset the day
    def reset_simulation(self):

        self.inv["sim_offset_days"] = 0
        self.save_and_refresh()
        
        messagebox.showinfo("Date Reset","Simulated date has been reset to today.")

    # Tab3: RECIPE RECOMMENDATION TAB
    def build_recipe_tab(self):
        recipe_tab.build_recipe_tab(self.recipe_frame,self)

    # Tab4: STATISTICS TAB

    def build_stats_tab(self):
        stats_tab.build_stats_tab(self.stats_frame,self)

    def refresh_stats_page(self):
        if not hasattr(self, "stats_canvas"):
            return
        stats_tab.refresh_stats_tab(self)


# PROGRAM ENTRY POINT

if __name__ == "__main__":

    app = FridgeApp()
    app.mainloop()
