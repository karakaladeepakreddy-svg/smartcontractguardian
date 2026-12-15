// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract ReviewBoard {
    struct Review {
        bool approved;
    }

    address public immutable coordinator;
    mapping(uint256 => Review) public reviews;

    uint256 public reviewCount;
    uint256 public approvedCount;
    bool public finalized;

    constructor() {
        coordinator = msg.sender;
    }

    modifier onlyCoordinator() {
        require(msg.sender == coordinator, "Coordinator only");
        _;
    }

    modifier whileOpen() {
        require(!finalized, "Board finalized");
        _;
    }

    function addReview() external onlyCoordinator whileOpen {
        reviewCount += 1;
        reviews[reviewCount] = Review({approved: false});
    }

    function setApproval(uint256 reviewId, bool approved)
        external
        onlyCoordinator
        whileOpen
    {
        require(reviewId > 0 && reviewId <= reviewCount, "Unknown review");

        Review storage review = reviews[reviewId];
        require(review.approved != approved, "Approval unchanged");

        review.approved = approved;
        if (approved) {
            approvedCount += 1;
        } else {
            approvedCount -= 1;
        }
    }

    function finalize() external onlyCoordinator whileOpen {
        require(reviewCount > 0, "No reviews");
        require(approvedCount == reviewCount, "Reviews pending");
        finalized = true;
    }
}