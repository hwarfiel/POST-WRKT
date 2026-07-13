# POST-WRKT

## Description
POST-WRKT is a social media app revolving around fitness. Through the app people can take a photo of there daily workout (NATTY) or upload a photo (NOT-NATTY) to post once daily. Think Like BeReal but for fitness.

## Tech Stack
| Backend | Python |
| Front-End | React-Native |
| Database | SQL |

### Design 

## Branding Guide
- Create a branding guide for the app, that fits the theme of the app.
- Use the logo in the static folder as the app logo

## Styling
- Make it modern and sleak
- Make light and dark mode avaible options for the app
- Model the App after things like instagram, but add a more fitness like color scheme to it

## Features

## Authentication
- Create an Account using Email and password
- Sign in using email and password
- Password Resets thorugh email

### Feed
- Displays all posted photos from today in order from newest to oldest. Each Photo posted should have the NATTY (in green) or NOT-NATTY (in red) tag.
- On each photo someone can give a muscle (just like a like button but with a muscle instead. 
- Allow people to hide photos they don't want to see on their feed
- create a feature to report people to for inapproiate content

### Post
- Once a day users can post a photo.
- Photos are considered NATTY if you take the photo in the app and post it, and NOT-NATTY if you upload the photo from the app.
- Make sure taking the photo in the app you can take it using the forward facing camera or rear facing camera.
- Make sure each photo is checked for nudity.

### Profile
- Each users profile can eithier be public (anyone can view thier profile and follow that profile) or private (users must send a follow request that is accepted by that user).
- The profile page should have a profile photo. They can change the profile photo whenever they want.
- Each Profile should display the total number of photos posted with the title (day's worked out)
- Each profile should have a streak of that has days in a row that a person has posted. If a user misses a day it resets to zero
- Each Profile should have a section were you can share your workout schedule publicly if you so desire.
- Make sure there is an option to delete your account if a user wants to (add messages to make sure they confirm they want to delete and let them knkow this action they can't take back)

### Discover
- See today's posts from public profiles of people within the area (still with natty and not-natty marks).
- Search for users to follow and send follow requests too (make sure the search can find people even with spelling errors).
- Suggested Friends from people near you in the area

### Special Notes
- When the app opens, open it up to the feed.

### Testing 
- Create a series of tests for the the app t make sure each time an update it deployed we know the app is working correctly.

### Special Developer Instructions
- Create A README file with instructions of how to launch this app on railway, the apple app store, and google play store.
- Use the Front-end design skill when creating the frontend of the app.
- Make sure all code is documented to I can go through it and know what it does and what it interacts with.

## Developer Accounts
- Create a special user type called Developer.
- The developer can view any profile wether it is public or private and can delete photos that are posted
- create a dashboard to review reported photos and delete them from the dahsboard
- The delveoper can ban accounts from the platform.
- Create an analyisc dashboard for the developer that displays useful information like user counts and other stuff like that (you can determine what should be there).

### Other Notes
- Fill in whatever I may have missed to make this app work.
- 
