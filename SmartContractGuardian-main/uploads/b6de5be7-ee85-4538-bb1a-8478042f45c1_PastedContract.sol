// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

interface ICounterObserver {
    function onCount(uint256 value) external;
}

contract GuardedCounter {
    uint256 public count;
    bool private locked;

    modifier nonReentrant() {
        require(!locked, "Reentrant call");
        locked = true;
        _;
        locked = false;
    }

    function incrementAndNotify(ICounterObserver observer)
        external
        nonReentrant
    {
        count += 1;
        observer.onCount(count);
    }
}