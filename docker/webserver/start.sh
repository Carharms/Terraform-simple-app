#!/bin/bash

# Start SSH service
service ssh start

# Start nginx
nginx -g "daemon off;" &

# Keep container running
tail -f /dev/null