# Python News App

A desktop news reader application built using Python and Tkinter. It fetches top US headlines using the NewsAPI and displays them through a modern, dark-themed graphical interface.

## Features

- Fetches top US headlines using NewsAPI.
- Displays article headlines, descriptions, sources, and publication dates.
- Loads and displays article images.
- Previous and Next navigation.
- Read Story button to open the complete article in a web browser.
- Keyboard navigation using Left and Right arrow keys.
- Background threading for network requests.
- Image caching to avoid unnecessary downloads.
- Custom rounded buttons with interactive hover and click effects.
- Handles unavailable images and API errors.

## Technologies Used

- Python
- Tkinter
- Pillow
- Requests
- NewsAPI
- Threading

## Installation

1. Clone this repository.
2. Navigate to the project directory.
3. Install the required dependencies:

```bash
pip install -r requirements.txt
```

4. Create a `.env` file in the project directory.
5. Add your NewsAPI key:

```env
NEWS_API_KEY=your_newsapi_key_here
```

6. Run the application:

```bash
python main.py
```

## Project Structure

```text
Python-News-App/
├── main.py
├── .env
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Purpose

This project was developed as part of my Python learning journey to practice API integration, HTTP requests, multithreading, GUI development, image processing, and handling external data.

## Author

GitHub: [annuscodes](https://github.com/annuscodes)