# Order race

This repo contains a simple ordering system that demonstrates a race condition in database code.  Users can see how many of an item are available, and they submit how many they want to order.  Processing an order requires three queries, and when multiple users submit orders at the same time, those queries can interleave in ways that allow too items to be ordered.

